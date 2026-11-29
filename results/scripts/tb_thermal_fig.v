`timescale 1ns/1ps
`default_nettype none
// Realistic thermal-ramp scenario for the report figure:
// V and I carry small sensor noise; temperature rises 0.5 degC per sample.
module tb_fig;
  reg clk = 0, rst_n = 0, ena = 1;
  reg [7:0] ui_in = 0, uio_in = 0;
  wire [7:0] uo_out, uio_out, uio_oe;
  tt_um_rvce_sv_pbs dut(.ui_in(ui_in), .uo_out(uo_out), .uio_in(uio_in), .uio_out(uio_out),
                        .uio_oe(uio_oe), .ena(ena), .clk(clk), .rst_n(rst_n));
  always #50 clk = ~clk;   // 10 MHz
  integer k, seed = 21; reg [15:0] v, i; reg [11:0] t;
  task sbyte(input [7:0] b); begin @(negedge clk); ui_in = b; uio_in = 1; @(negedge clk); uio_in = 0; end endtask
  task sample; begin
    sbyte(v[15:8]); sbyte(v[7:0]); sbyte(i[15:8]); sbyte(i[7:0]); sbyte(t[11:4]); sbyte({4'h0, t[3:0]});
    @(negedge clk); uio_in = 2;
    while (!uio_out[7]) @(negedge clk);   // BUSY rises a few clocks after commit
    uio_in = 0;
    while (uio_out[7]) @(negedge clk);
    repeat (40) @(negedge clk);
  end endtask
  initial begin
    $dumpfile("fig.vcd"); $dumpvars(0, tb_fig);
    repeat (10) @(negedge clk); rst_n = 1; repeat (2) @(negedge clk);
    for (k = 0; k < 64; k = k + 1) begin
      v = 3700 + ($random(seed) % 4); i = 200 + ($random(seed) % 4);
      t = (k < 6) ? 300 : 300 + 5 * (k - 6);
      sample;
    end
    $finish;
  end
endmodule

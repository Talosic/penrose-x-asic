read_lef $::env(TECH_LEF)
read_lef $::env(CELL_LEF)
read_liberty $::env(LIBERTY)
read_verilog $::env(NETLIST)
link_design $::env(TOP)
create_clock -name core_clk -period 20 [get_ports clk]
read_vcd -scope $::env(SCOPE) $::env(VCD)
report_activity_annotation
report_power -digits 12

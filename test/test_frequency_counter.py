import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ClockCycles
from test_seven_segment import read_segments
import random, os

ASSERT = True
if "NOASSERT" in os.environ:
    ASSERT = False

async def reset(dut):
    dut.reset_n.value = 0
    dut.period_load.value = 0
    await ClockCycles(dut.clk, 5)
    dut.reset_n.value = 1;
    await ClockCycles(dut.clk, 5)

async def update_period(dut, period):
    dut.period_load.value = 1
    dut.period.value = period
    await ClockCycles(dut.clk, 1)
    dut.period_load.value = 0
    await ClockCycles(dut.clk, 1)

@cocotb.test()
async def test_load(dut):
    clock = Clock(dut.clk, 10, units="us")
    cocotb.start_soon(clock.start())
    await reset(dut)
    for period in range(0, 2000, 100):
        await update_period(dut, period)
        if ASSERT:
            assert dut.update_period == period

@cocotb.test()
async def test_all(dut):
    clock_mhz = 12
    clk_period_ns = round(1/clock_mhz * 1000, 2)
    dut._log.info("input clock = %d MHz, period = %.2f ns" %  (clock_mhz, clk_period_ns))

    clock = Clock(dut.clk, clk_period_ns, units="ns")
    clock_sig = cocotb.start_soon(clock.start())
    await reset(dut)
   
    # adjust the update period to match clock freq
    period = clock_mhz * 100 - 1
    await update_period(dut, period)
    
    # the update period is 100us, so each count on the display is worth 10 kHz: 69 means 690 kHz
    for input_freq in [10, 69, 90]:
        # create an input signal
        period_us = round((1/input_freq) * 100, 3)
        dut._log.info("input freq = %d kHz, period = %.2f us" %  (input_freq * 10, period_us))
        input_signal = cocotb.start_soon(Clock(dut.signal, period_us,  units="us").start())

        # give it 4 update periods to allow counters to adjust
        await ClockCycles(dut.clk, period * 4)
        measured_freq = await read_segments(dut)
        dut._log.info(f"measured frequency {measured_freq * 10} kHz (display shows {measured_freq})")
        if ASSERT:
            assert measured_freq == input_freq

        # kill signal
        input_signal.kill()

    clock_sig.kill()

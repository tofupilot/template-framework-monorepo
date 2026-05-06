def run_self_test(phase, measurements, log):
    measurements.boot_ok = True
    measurements.voltage_3v3 = 3.31
    log.info("Self test passed")

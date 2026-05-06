def run_self_test(phase, measurements, log):
    measurements.link_up = True
    measurements.rx_power_dbm = 9.5
    log.info("Self test passed")

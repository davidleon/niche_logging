import time
import os
import logging
from niche_logging.logging_config import setup_logging, get_adaptive_logger
from niche_logging.adaptive_logger import LogLevel, LogCategory, LoggerConfig
import logging # Keep standard logging for potential debug output

# Ensure logging is set up with a specific config for testing
def run_test():
    # Clean up previous log files
    if os.path.exists("adaptive_sampling.log"):
        os.remove("adaptive_sampling.log")
    for f in os.listdir('.'):
        if f.startswith("adaptive_sampling.log."):
            os.remove(f)

    # Setup logging with a custom config for testing
    test_config = LoggerConfig(
        min_level=LogLevel.TRACE,
        low_frequency_threshold=2,
        high_frequency_threshold=10,
        max_bytes_per_second=1 * 1024, # 1KB/sec for easy testing
        max_bytes_per_file=10 * 1024, # 10KB for easy rotation
        base_sampling_rate=0.05, # 5% sampling for high frequency
        log_file_path="adaptive_sampling.log"
    )
    setup_logging(config=test_config) # Pass the config directly
    logger = get_adaptive_logger()

    print("Starting AdaptiveLogger test...")
    print(f"Log file: {test_config.log_file_path}")
    print(f"Max bytes per second: {test_config.max_bytes_per_second} bytes")
    print(f"Max bytes per file: {test_config.max_bytes_per_file} bytes")

    # Test low frequency boost and basic logging
    print("\n--- Testing Low Frequency Boost ---")
    for i in range(5):
        logger.info(LogCategory.COMPUTATION, f"Low frequency log entry {i}")
        time.sleep(0.6) # Keep frequency low

    # Test high frequency throttling and rate limiting
    print("\n--- Testing High Frequency Throttling and Rate Limiting ---")
    start_time = time.time()
    log_count = 0
    duration = 5 # seconds
    
    print(f"Logging at high frequency for {duration} seconds...")
    while time.time() - start_time < duration:
        logger.debug(LogCategory.ENGINE, f"High frequency log entry {log_count} - This should be throttled.")
        log_count += 1
        time.sleep(0.0001) # Simulate rapid calls, adjust as needed

    print(f"Attempted {log_count} high frequency logs.")
    
    # Check runtime statistics after high frequency logging
    stats_after_high_freq = logger.get_runtime_statistics()
    print(f"Global bytes per second after high frequency test: {stats_after_high_freq['global_bytes_per_second']} bytes (expected <= {test_config.max_bytes_per_second})")
    print("Check 'adaptive_sampling.log' for sampled entries and rate limiting effects.")

    # Test file rotation
    print("\n--- Testing File Rotation ---")
    print("\n--- Testing File Rotation ---")
    print("Generating large volume of logs to trigger file rotation...")
    large_message = "A" * 500 # 500 bytes per message
    rotation_log_count = 0
    start_rotation_time = time.time()
    
    # Ensure the log file exists before checking its size
    with open(test_config.log_file_path, 'a') as f:
        f.write("")

    initial_file_size = os.path.getsize(test_config.log_file_path)
    
    # Generate enough for 2 rotations, but with a time limit
    while os.path.getsize(test_config.log_file_path) < initial_file_size + test_config.max_bytes_per_file * 2:
        logger.info(LogCategory.IO, f"File rotation test log {rotation_log_count}: {large_message}")
        rotation_log_count += 1
        time.sleep(0.001) # Small delay to allow for file writes and prevent CPU hogging
        if time.time() - start_rotation_time > 15: # Increased timeout
            print("Rotation test timed out.")
            break
    print(f"Generated {rotation_log_count} logs for rotation test.")
    print("Check for 'adaptive_sampling.log' and 'adaptive_sampling.log.TIMESTAMP' files.")

    # Test configurable filtering
    print("\n--- Testing Configurable Filtering ---")
    # Disable ENGINE category
    logger.set_category_filter(LogCategory.ENGINE, False)
    logger.debug(LogCategory.ENGINE, "This log from ENGINE category should NOT appear.")
    logger.info(LogCategory.COMPUTATION, "This log from COMPUTATION category SHOULD appear.")

    # Enable ENGINE category, disable a specific function
    logger.set_category_filter(LogCategory.ENGINE, True)
    def filtered_function():
        logger.debug(LogCategory.ENGINE, "This log from filtered_function should NOT appear.")
    
    logger.set_function_filter(f"{__name__}.filtered_function", False)
    filtered_function()
    logger.debug(LogCategory.ENGINE, "This log from another part of ENGINE category SHOULD appear.")

    # Test runtime statistics
    print("\n--- Testing Runtime Statistics ---")
    stats = logger.get_runtime_statistics()
    print(f"Global bytes per second: {stats['global_bytes_per_second']}")
    print("Location stats (showing some):")
    for i, (loc, s) in enumerate(stats['location_stats'].items()):
        if i >= 3: break # Print only first 3 for brevity
        print(f"  {loc}: Call Count={s['call_count']}, Sampling Rate={s['sampling_rate']:.2f}")


    print("\n--- Test Complete ---")
    print("Please inspect the generated log files to verify adaptive sampling, rate limiting, file rotation, and filtering.")

if __name__ == "__main__":
    run_test()

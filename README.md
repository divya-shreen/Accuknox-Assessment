# System Health Monitoring & Application Health Checker

This repository contains two comprehensive Python scripts that fulfill objectives 1 and 4 from the provided list:

1. **System Health Monitoring Script** - Monitors Linux/Windows system health metrics
2. **Application Health Checker Script** - Monitors application uptime and HTTP status codes

## 🚀 Quick Start

### Installation

1. Install Python 3.7+ if not already installed
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

### Basic Usage

**System Health Monitor:**

```bash
# Single health check
python system_health_monitor.py

# Continuous monitoring (runs every 60 seconds by default)
python system_health_monitor.py --continuous

# Custom monitoring interval
python system_health_monitor.py --continuous --interval 30
```

**Application Health Checker:**

```bash
# Single health check of all configured applications
python app_health_checker.py

# Continuous monitoring
python app_health_checker.py --continuous

# Add a new application to monitor
python app_health_checker.py --add-app "My API" "https://api.example.com/health"
```

## 📊 System Health Monitor

### Features

- **CPU Usage Monitoring**: Tracks CPU utilization percentage
- **Memory Usage Monitoring**: Monitors RAM usage, available memory, and swap
- **Disk Space Monitoring**: Checks disk usage across all mounted filesystems
- **Process Monitoring**: Tracks running processes, top CPU/memory consumers
- **Configurable Thresholds**: Set custom alert thresholds for each metric
- **Alerting System**: Console and log file alerts when thresholds are exceeded
- **Detailed Reporting**: Comprehensive system health reports with timestamps

### Default Thresholds

- CPU Usage: > 80%
- Memory Usage: > 85%
- Disk Usage: > 90%
- Process Count: > 500

### Configuration

The script creates a `health_config.json` file on first run. Customize thresholds and monitoring settings:

```json
{
  "thresholds": {
    "cpu_percent": 80.0,
    "memory_percent": 85.0,
    "disk_percent": 90.0,
    "max_processes": 500
  },
  "monitoring": {
    "interval_seconds": 60,
    "log_file": "system_health.log",
    "alert_cooldown_minutes": 5
  },
  "processes_to_monitor": ["python", "nginx", "apache2", "mysql", "postgres"]
}
```

### Sample Output

```
============================================================
SYSTEM HEALTH REPORT - 2025-09-27T10:30:45.123456
============================================================

🖥️  CPU Usage: 45.2%
🧠 Memory Usage: 67.8% (5.4GB / 8.0GB)
   Available: 2.6GB

💾 Disk Usage:
   C:\ (C:\): 72.3% - 125.4GB free
   D:\ (D:\): 45.1% - 250.8GB free

⚙️  Processes: 234 running

   Top CPU consumers:
     PID 1234: chrome.exe (12.5%)
     PID 5678: python.exe (8.3%)
     PID 9012: code.exe (5.2%)

   Top Memory consumers:
     PID 1234: chrome.exe (15.8%)
     PID 3456: firefox.exe (12.1%)
     PID 7890: docker.exe (9.4%)

   Monitored processes:
     ✅ python: 3 instances
     ❌ nginx: 0 instances
     ✅ mysql: 1 instances

✅ All metrics within normal thresholds
============================================================
```

## 🌐 Application Health Checker

### Features

- **HTTP Status Code Monitoring**: Checks if applications return expected status codes
- **Response Time Tracking**: Monitors application response times
- **Concurrent Health Checks**: Tests multiple applications simultaneously
- **Retry Logic**: Configurable retry attempts with exponential backoff
- **Degraded State Detection**: Identifies slow-responding applications
- **Detailed Reporting**: Comprehensive health reports with performance metrics
- **JSON Report Export**: Saves detailed results to JSON files
- **Flexible Configuration**: Support for different timeouts and check intervals per application

### Application States

- **🟢 UP**: Application is responding correctly with expected status codes
- **🟡 DEGRADED**: Application is responding but slowly (>5 seconds by default)
- **🔴 DOWN**: Application is not responding or returning unexpected status codes

### Configuration

The script creates an `app_health_config.json` file on first run:

```json
{
  "applications": [
    {
      "name": "Example API",
      "url": "https://httpbin.org/status/200",
      "expected_status_codes": [200],
      "timeout": 10,
      "check_interval": 60
    },
    {
      "name": "Example Website",
      "url": "https://httpbin.org/get",
      "expected_status_codes": [200],
      "timeout": 15,
      "check_interval": 300
    }
  ],
  "global_settings": {
    "timeout": 10,
    "max_retries": 3,
    "retry_delay": 5,
    "log_file": "app_health.log",
    "report_file": "health_report.json",
    "degraded_threshold_ms": 5000
  }
}
```

### Sample Output

```
======================================================================
APPLICATION HEALTH REPORT - 2025-09-27T10:30:45.123456
======================================================================

📊 SUMMARY:
   Total Applications: 4
   🟢 Up: 3
   🟡 Degraded: 1
   🔴 Down: 0
   Overall Health: 100.0%

⚡ PERFORMANCE:
   Average Response Time: 1250ms
   Fastest Response: 245ms
   Slowest Response: 4800ms

📋 DETAILED RESULTS:

   🟢 Main Website
      URL: https://example.com
      Status: UP
      HTTP Status: 200
      Response Time: 245ms

   🟢 API Gateway
      URL: https://api.example.com/health
      Status: UP
      HTTP Status: 200
      Response Time: 890ms

   🟡 Legacy Service
      URL: https://legacy.example.com/status
      Status: DEGRADED
      HTTP Status: 200
      Response Time: 4800ms

   🟢 Database API
      URL: https://db-api.example.com/ping
      Status: UP
      HTTP Status: 200
      Response Time: 456ms
======================================================================
```

## 📁 File Structure

```
solution2/
├── system_health_monitor.py      # System health monitoring script
├── app_health_checker.py         # Application health checker script
├── requirements.txt              # Python dependencies
├── README.md                     # This documentation
├── health_config.json            # System monitor configuration (auto-generated)
├── app_health_config.json        # App health checker configuration (auto-generated)
├── system_health.log             # System health monitoring logs
├── app_health.log                # Application health checking logs
└── health_report.json            # Latest application health report
```

## 🔧 Advanced Usage

### System Health Monitor

**Custom Configuration File:**

```bash
python system_health_monitor.py --config /path/to/custom_config.json
```

**Integration with Cron (Linux):**

```bash
# Add to crontab for hourly checks
0 * * * * /usr/bin/python3 /path/to/system_health_monitor.py
```

### Application Health Checker

**Custom Timeout:**

```bash
python app_health_checker.py --timeout 30
```

**Adding Applications Programmatically:**

```python
from app_health_checker import ApplicationHealthChecker

checker = ApplicationHealthChecker()
checker.add_application("My Service", "https://myservice.com/health", [200, 201])
```

## 🚨 Alerting and Notifications

### System Health Monitor

- Logs alerts to both console and log file
- Configurable alert cooldown periods
- Structured logging for integration with log aggregation systems

### Application Health Checker

- Detailed error messages for troubleshooting
- JSON reports for integration with monitoring dashboards
- Webhook support (configurable in config file)

## 🔍 Troubleshooting

### Common Issues

1. **Permission Errors (System Monitor)**

   - Run with appropriate permissions to access system metrics
   - Some disk partitions may be inaccessible

2. **Network Timeouts (Application Checker)**

   - Increase timeout values in configuration
   - Check network connectivity to target applications

3. **High CPU Usage**
   - Increase monitoring intervals
   - Reduce number of concurrent health checks

### Logging

Both scripts provide detailed logging:

- **INFO**: Normal operations and successful checks
- **WARNING**: Threshold violations and degraded performance
- **ERROR**: Failed checks and system errors

## 📋 Requirements

- Python 3.7+
- psutil (for system monitoring)
- requests (for HTTP health checks)
- Standard library modules (logging, json, time, etc.)

## 🤝 Contributing

Feel free to enhance these scripts by:

- Adding new monitoring metrics
- Implementing additional notification channels
- Creating web dashboards for visualization
- Adding database storage for historical data

## 📄 License

These scripts are provided as examples for system and application monitoring. Use and modify as needed for your specific requirements.
"# Accuknox-Assessment" 

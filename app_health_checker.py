#!/usr/bin/env python3
"""
Application Health Checker Script
Monitors application uptime and health by checking HTTP status codes.
Determines if applications are 'up' (functioning correctly) or 'down' (unavailable).
"""

import requests
import time
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse
import concurrent.futures
from dataclasses import dataclass, asdict

@dataclass
class HealthCheckResult:
    """Data class to store health check results."""
    url: str
    status: str  # 'up', 'down', 'degraded'
    status_code: Optional[int]
    response_time: float
    error_message: Optional[str]
    timestamp: str
    
class ApplicationHealthChecker:
    def __init__(self, config_file: str = "app_health_config.json"):
        """Initialize the application health checker with configuration."""
        self.config = self.load_config(config_file)
        self.setup_logging()
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'HealthChecker/1.0'})
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file or use defaults."""
        default_config = {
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
                "alert_on_failure": True,
                "degraded_threshold_ms": 5000
            },
            "notifications": {
                "webhook_url": "",
                "email_alerts": False
            }
        }
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                    # Merge user config with defaults
                    for key, value in user_config.items():
                        if isinstance(value, dict) and key in default_config:
                            default_config[key].update(value)
                        else:
                            default_config[key] = value
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading config file: {e}. Using defaults.")
        else:
            # Create default config file
            with open(config_file, 'w') as f:
                json.dump(default_config, f, indent=2)
            print(f"Created default config file: {config_file}")
            
        return default_config
    
    def setup_logging(self):
        """Setup logging configuration."""
        log_file = self.config["global_settings"]["log_file"]
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def check_single_application(self, app_config: Dict[str, Any]) -> HealthCheckResult:
        """Check the health of a single application."""
        url = app_config["url"]
        name = app_config.get("name", url)
        timeout = app_config.get("timeout", self.config["global_settings"]["timeout"])
        expected_codes = app_config.get("expected_status_codes", [200])
        max_retries = self.config["global_settings"]["max_retries"]
        retry_delay = self.config["global_settings"]["retry_delay"]
        degraded_threshold = self.config["global_settings"]["degraded_threshold_ms"]
        
        self.logger.info(f"Checking health of {name} ({url})")
        
        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                response = self.session.get(url, timeout=timeout, allow_redirects=True)
                response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                
                # Determine status based on response code and response time
                if response.status_code in expected_codes:
                    if response_time > degraded_threshold:
                        status = "degraded"
                        self.logger.warning(f"{name} is responding slowly: {response_time:.0f}ms")
                    else:
                        status = "up"
                        self.logger.info(f"{name} is healthy: {response.status_code} in {response_time:.0f}ms")
                else:
                    status = "down"
                    self.logger.error(f"{name} returned unexpected status: {response.status_code}")
                
                return HealthCheckResult(
                    url=url,
                    status=status,
                    status_code=response.status_code,
                    response_time=response_time,
                    error_message=None if status != "down" else f"Unexpected status code: {response.status_code}",
                    timestamp=datetime.now().isoformat()
                )
                
            except requests.exceptions.Timeout:
                error_msg = f"Timeout after {timeout}s"
                self.logger.error(f"{name} health check failed: {error_msg}")
                if attempt < max_retries:
                    self.logger.info(f"Retrying {name} in {retry_delay}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    continue
                    
            except requests.exceptions.ConnectionError as e:
                error_msg = f"Connection error: {str(e)}"
                self.logger.error(f"{name} health check failed: {error_msg}")
                if attempt < max_retries:
                    self.logger.info(f"Retrying {name} in {retry_delay}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    continue
                    
            except requests.exceptions.RequestException as e:
                error_msg = f"Request error: {str(e)}"
                self.logger.error(f"{name} health check failed: {error_msg}")
                if attempt < max_retries:
                    self.logger.info(f"Retrying {name} in {retry_delay}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    continue
        
        # If we get here, all retries failed
        return HealthCheckResult(
            url=url,
            status="down",
            status_code=None,
            response_time=0.0,
            error_message=error_msg,
            timestamp=datetime.now().isoformat()
        )
    
    def check_all_applications(self) -> List[HealthCheckResult]:
        """Check the health of all configured applications concurrently."""
        applications = self.config["applications"]
        results = []
        
        # Use ThreadPoolExecutor for concurrent health checks
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_app = {
                executor.submit(self.check_single_application, app): app 
                for app in applications
            }
            
            for future in concurrent.futures.as_completed(future_to_app):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    app = future_to_app[future]
                    self.logger.error(f"Error checking {app.get('name', app['url'])}: {e}")
                    results.append(HealthCheckResult(
                        url=app["url"],
                        status="down",
                        status_code=None,
                        response_time=0.0,
                        error_message=str(e),
                        timestamp=datetime.now().isoformat()
                    ))
        
        return results
    
    def generate_summary_report(self, results: List[HealthCheckResult]) -> Dict[str, Any]:
        """Generate a summary report from health check results."""
        total_apps = len(results)
        up_count = sum(1 for r in results if r.status == "up")
        down_count = sum(1 for r in results if r.status == "down")
        degraded_count = sum(1 for r in results if r.status == "degraded")
        
        # Calculate average response time for healthy apps
        healthy_response_times = [r.response_time for r in results if r.status in ["up", "degraded"] and r.response_time > 0]
        avg_response_time = sum(healthy_response_times) / len(healthy_response_times) if healthy_response_times else 0
        
        summary = {
            "timestamp": datetime.now().isoformat(),
            "total_applications": total_apps,
            "summary": {
                "up": up_count,
                "down": down_count,
                "degraded": degraded_count,
                "health_percentage": (up_count / total_apps * 100) if total_apps > 0 else 0
            },
            "performance": {
                "average_response_time_ms": round(avg_response_time, 2),
                "fastest_response_ms": min(healthy_response_times) if healthy_response_times else 0,
                "slowest_response_ms": max(healthy_response_times) if healthy_response_times else 0
            },
            "details": [asdict(result) for result in results]
        }
        
        return summary
    
    def save_report(self, summary: Dict[str, Any]) -> None:
        """Save the health report to a JSON file."""
        report_file = self.config["global_settings"]["report_file"]
        try:
            with open(report_file, 'w') as f:
                json.dump(summary, f, indent=2)
            self.logger.info(f"Health report saved to {report_file}")
        except IOError as e:
            self.logger.error(f"Failed to save report: {e}")
    
    def print_detailed_report(self, summary: Dict[str, Any]) -> None:
        """Print a detailed health report to console."""
        print("="*70)
        print(f"APPLICATION HEALTH REPORT - {summary['timestamp']}")
        print("="*70)
        
        # Summary statistics
        print(f"\n📊 SUMMARY:")
        print(f"   Total Applications: {summary['total_applications']}")
        print(f"   🟢 Up: {summary['summary']['up']}")
        print(f"   🟡 Degraded: {summary['summary']['degraded']}")
        print(f"   🔴 Down: {summary['summary']['down']}")
        print(f"   Overall Health: {summary['summary']['health_percentage']:.1f}%")
        
        # Performance metrics
        if summary['performance']['average_response_time_ms'] > 0:
            print(f"\n⚡ PERFORMANCE:")
            print(f"   Average Response Time: {summary['performance']['average_response_time_ms']:.0f}ms")
            print(f"   Fastest Response: {summary['performance']['fastest_response_ms']:.0f}ms")
            print(f"   Slowest Response: {summary['performance']['slowest_response_ms']:.0f}ms")
        
        # Detailed results
        print(f"\n📋 DETAILED RESULTS:")
        for detail in summary['details']:
            status_emoji = {"up": "🟢", "degraded": "🟡", "down": "🔴"}.get(detail['status'], "⚪")
            
            app_name = next((app['name'] for app in self.config['applications'] if app['url'] == detail['url']), detail['url'])
            
            print(f"\n   {status_emoji} {app_name}")
            print(f"      URL: {detail['url']}")
            print(f"      Status: {detail['status'].upper()}")
            
            if detail['status_code']:
                print(f"      HTTP Status: {detail['status_code']}")
            
            if detail['response_time'] > 0:
                print(f"      Response Time: {detail['response_time']:.0f}ms")
            
            if detail['error_message']:
                print(f"      Error: {detail['error_message']}")
        
        print("="*70)
    
    def run_single_check(self) -> Dict[str, Any]:
        """Run a single health check for all applications."""
        self.logger.info("Starting application health check...")
        
        results = self.check_all_applications()
        summary = self.generate_summary_report(results)
        
        self.print_detailed_report(summary)
        self.save_report(summary)
        
        # Log overall status
        total_issues = summary['summary']['down'] + summary['summary']['degraded']
        if total_issues == 0:
            self.logger.info("All applications are healthy")
        else:
            self.logger.warning(f"Found {total_issues} application(s) with issues")
        
        return summary
    
    def run_continuous_monitoring(self) -> None:
        """Run continuous monitoring for all applications."""
        self.logger.info("Starting continuous application health monitoring...")
        
        try:
            while True:
                summary = self.run_single_check()
                
                # Find the minimum check interval
                min_interval = min(app.get('check_interval', 300) for app in self.config['applications'])
                
                self.logger.info(f"Next check in {min_interval} seconds...")
                time.sleep(min_interval)
                
        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error during monitoring: {e}")
    
    def add_application(self, name: str, url: str, expected_codes: List[int] = None, timeout: int = None) -> None:
        """Add a new application to monitor."""
        if expected_codes is None:
            expected_codes = [200]
        
        new_app = {
            "name": name,
            "url": url,
            "expected_status_codes": expected_codes,
            "timeout": timeout or self.config["global_settings"]["timeout"],
            "check_interval": 300
        }
        
        self.config["applications"].append(new_app)
        self.logger.info(f"Added application: {name} ({url})")

def main():
    """Main function to run the application health checker."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Application Health Checker")
    parser.add_argument("--config", default="app_health_config.json", help="Configuration file path")
    parser.add_argument("--continuous", action="store_true", help="Run continuous monitoring")
    parser.add_argument("--add-app", nargs=2, metavar=("NAME", "URL"), help="Add a new application to monitor")
    parser.add_argument("--timeout", type=int, help="Override default timeout")
    
    args = parser.parse_args()
    
    checker = ApplicationHealthChecker(args.config)
    
    # Override timeout if provided
    if args.timeout:
        checker.config["global_settings"]["timeout"] = args.timeout
    
    # Add new application if requested
    if args.add_app:
        name, url = args.add_app
        checker.add_application(name, url)
        return
    
    if args.continuous:
        checker.run_continuous_monitoring()
    else:
        checker.run_single_check()

if __name__ == "__main__":
    main()

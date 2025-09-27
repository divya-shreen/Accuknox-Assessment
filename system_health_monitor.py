#!/usr/bin/env python3
"""
System Health Monitoring Script
Monitors CPU usage, memory usage, disk space, and running processes.
Sends alerts when metrics exceed predefined thresholds.
"""

import psutil
import logging
import time
import json
import os
from datetime import datetime
from typing import Dict, List, Any

class SystemHealthMonitor:
    def __init__(self, config_file: str = "health_config.json"):
        """Initialize the system health monitor with configuration."""
        self.config = self.load_config(config_file)
        self.setup_logging()
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file or use defaults."""
        default_config = {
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
        log_file = self.config["monitoring"]["log_file"]
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()  # Also log to console
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        return psutil.cpu_percent(interval=1)
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get current memory usage statistics."""
        memory = psutil.virtual_memory()
        return {
            "percent": memory.percent,
            "available_gb": memory.available / (1024**3),
            "used_gb": memory.used / (1024**3),
            "total_gb": memory.total / (1024**3)
        }
    
    def get_disk_usage(self) -> List[Dict[str, Any]]:
        """Get disk usage for all mounted filesystems."""
        disk_usage = []
        for partition in psutil.disk_partitions():
            try:
                partition_usage = psutil.disk_usage(partition.mountpoint)
                disk_usage.append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "fstype": partition.fstype,
                    "percent": (partition_usage.used / partition_usage.total) * 100,
                    "free_gb": partition_usage.free / (1024**3),
                    "used_gb": partition_usage.used / (1024**3),
                    "total_gb": partition_usage.total / (1024**3)
                })
            except PermissionError:
                # Skip inaccessible partitions
                continue
        return disk_usage
    
    def get_process_info(self) -> Dict[str, Any]:
        """Get information about running processes."""
        processes = list(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']))
        total_processes = len(processes)
        
        # Get top CPU and memory consuming processes
        cpu_sorted = sorted(processes, key=lambda p: p.info['cpu_percent'] or 0, reverse=True)[:5]
        memory_sorted = sorted(processes, key=lambda p: p.info['memory_percent'] or 0, reverse=True)[:5]
        
        # Check for monitored processes
        monitored_processes = {}
        for process_name in self.config["processes_to_monitor"]:
            count = sum(1 for p in processes if process_name.lower() in (p.info['name'] or '').lower())
            monitored_processes[process_name] = count
        
        return {
            "total_count": total_processes,
            "top_cpu": [{"pid": p.info['pid'], "name": p.info['name'], "cpu_percent": p.info['cpu_percent']} for p in cpu_sorted],
            "top_memory": [{"pid": p.info['pid'], "name": p.info['name'], "memory_percent": p.info['memory_percent']} for p in memory_sorted],
            "monitored_processes": monitored_processes
        }
    
    def check_thresholds(self, metrics: Dict[str, Any]) -> List[str]:
        """Check if any metrics exceed thresholds and return alerts."""
        alerts = []
        thresholds = self.config["thresholds"]
        
        # Check CPU usage
        if metrics["cpu"]["percent"] > thresholds["cpu_percent"]:
            alerts.append(f"HIGH CPU USAGE: {metrics['cpu']['percent']:.1f}% (threshold: {thresholds['cpu_percent']}%)")
        
        # Check memory usage
        if metrics["memory"]["percent"] > thresholds["memory_percent"]:
            alerts.append(f"HIGH MEMORY USAGE: {metrics['memory']['percent']:.1f}% (threshold: {thresholds['memory_percent']}%)")
        
        # Check disk usage
        for disk in metrics["disk"]:
            if disk["percent"] > thresholds["disk_percent"]:
                alerts.append(f"HIGH DISK USAGE: {disk['device']} ({disk['mountpoint']}) {disk['percent']:.1f}% (threshold: {thresholds['disk_percent']}%)")
        
        # Check process count
        if metrics["processes"]["total_count"] > thresholds["max_processes"]:
            alerts.append(f"HIGH PROCESS COUNT: {metrics['processes']['total_count']} (threshold: {thresholds['max_processes']})")
        
        return alerts
    
    def collect_metrics(self) -> Dict[str, Any]:
        """Collect all system metrics."""
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu": {"percent": self.get_cpu_usage()},
            "memory": self.get_memory_usage(),
            "disk": self.get_disk_usage(),
            "processes": self.get_process_info()
        }
    
    def generate_report(self, metrics: Dict[str, Any], alerts: List[str]) -> str:
        """Generate a formatted report of system health."""
        report = []
        report.append("="*60)
        report.append(f"SYSTEM HEALTH REPORT - {metrics['timestamp']}")
        report.append("="*60)
        
        # CPU Information
        report.append(f"\n🖥️  CPU Usage: {metrics['cpu']['percent']:.1f}%")
        
        # Memory Information
        mem = metrics['memory']
        report.append(f"🧠 Memory Usage: {mem['percent']:.1f}% ({mem['used_gb']:.1f}GB / {mem['total_gb']:.1f}GB)")
        report.append(f"   Available: {mem['available_gb']:.1f}GB")
        
        # Disk Information
        report.append(f"\n💾 Disk Usage:")
        for disk in metrics['disk']:
            report.append(f"   {disk['device']} ({disk['mountpoint']}): {disk['percent']:.1f}% - {disk['free_gb']:.1f}GB free")
        
        # Process Information
        proc = metrics['processes']
        report.append(f"\n⚙️  Processes: {proc['total_count']} running")
        
        # Top CPU processes
        report.append(f"\n   Top CPU consumers:")
        for p in proc['top_cpu'][:3]:
            if p['cpu_percent']:
                report.append(f"     PID {p['pid']}: {p['name']} ({p['cpu_percent']:.1f}%)")
        
        # Top Memory processes
        report.append(f"\n   Top Memory consumers:")
        for p in proc['top_memory'][:3]:
            if p['memory_percent']:
                report.append(f"     PID {p['pid']}: {p['name']} ({p['memory_percent']:.1f}%)")
        
        # Monitored processes
        report.append(f"\n   Monitored processes:")
        for name, count in proc['monitored_processes'].items():
            status = "✅" if count > 0 else "❌"
            report.append(f"     {status} {name}: {count} instances")
        
        # Alerts
        if alerts:
            report.append(f"\n🚨 ALERTS:")
            for alert in alerts:
                report.append(f"   ⚠️  {alert}")
        else:
            report.append(f"\n✅ All metrics within normal thresholds")
        
        report.append("="*60)
        return "\n".join(report)
    
    def run_single_check(self) -> None:
        """Run a single health check and display results."""
        self.logger.info("Starting system health check...")
        
        metrics = self.collect_metrics()
        alerts = self.check_thresholds(metrics)
        report = self.generate_report(metrics, alerts)
        
        print(report)
        
        if alerts:
            self.logger.warning(f"System health alerts detected: {len(alerts)} issues")
            for alert in alerts:
                self.logger.warning(alert)
        else:
            self.logger.info("System health check completed - all metrics normal")
    
    def run_continuous_monitoring(self) -> None:
        """Run continuous monitoring with specified interval."""
        interval = self.config["monitoring"]["interval_seconds"]
        self.logger.info(f"Starting continuous monitoring (interval: {interval}s)")
        
        try:
            while True:
                self.run_single_check()
                time.sleep(interval)
        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error during monitoring: {e}")

def main():
    """Main function to run the system health monitor."""
    import argparse
    
    parser = argparse.ArgumentParser(description="System Health Monitor")
    parser.add_argument("--config", default="health_config.json", help="Configuration file path")
    parser.add_argument("--continuous", action="store_true", help="Run continuous monitoring")
    parser.add_argument("--interval", type=int, help="Monitoring interval in seconds")
    
    args = parser.parse_args()
    
    monitor = SystemHealthMonitor(args.config)
    
    # Override interval if provided
    if args.interval:
        monitor.config["monitoring"]["interval_seconds"] = args.interval
    
    if args.continuous:
        monitor.run_continuous_monitoring()
    else:
        monitor.run_single_check()

if __name__ == "__main__":
    main()

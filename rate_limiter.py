"""Rate limiter for Gemini API calls"""

import time
import json
from pathlib import Path
from collections import deque
from threading import Lock
from typing import Optional


class GeminiRateLimiter:
    """
    Rate limiter for Gemini API calls with per-minute and per-day limits
    
    Rate limits based on user's dashboard:
    - gemini-2.5-flash (understanding): RPM: 1K, RPD: 10K
    - gemini-2.5-flash-preview-image (generation): RPM: 500, RPD: 2K
    """
    
    def __init__(
        self,
        rpm_limit: int = 500,  # Conservative: use lower limit
        rpd_limit: int = 2000,  # Conservative: use lower limit
        tpm_limit: Optional[int] = None,  # Not tracking tokens for now
        safety_margin: float = 0.95,  # Use 95% of limit to be safe
        stats_file: Optional[str] = None  # Path to JSON file for persisting stats
    ):
        """
        Initialize rate limiter
        
        Args:
            rpm_limit: Requests per minute limit
            rpd_limit: Requests per day limit
            tpm_limit: Tokens per minute limit (optional, not used currently)
            safety_margin: Safety margin to apply to limits (default 0.95)
            stats_file: Path to JSON file for persisting stats (optional)
        """
        # Apply safety margin to be conservative
        self.rpm_limit = int(rpm_limit * safety_margin)
        self.rpd_limit = int(rpd_limit * safety_margin)
        self.tpm_limit = tpm_limit
        self.stats_file = stats_file
        
        # Track requests per minute (sliding window)
        self.rpm_requests = deque()  # Timestamps of requests
        self.rpm_lock = Lock()
        
        # Track requests per day
        self.rpd_count = 0
        self.rpd_reset_time = time.time() + 86400  # Reset in 24 hours
        self.rpd_lock = Lock()
        
        # Statistics
        self.total_requests = 0
        self.rate_limit_hits = 0
        self.total_wait_time = 0.0
        
        # Load persisted stats if file exists
        if self.stats_file:
            self.load_stats()
    
    def _clean_old_requests(self):
        """Remove requests older than 1 minute"""
        current_time = time.time()
        while self.rpm_requests and self.rpm_requests[0] < current_time - 60:
            self.rpm_requests.popleft()
    
    def _reset_daily_limit_if_needed(self):
        """Reset daily counter if 24 hours have passed"""
        current_time = time.time()
        if current_time >= self.rpd_reset_time:
            self.rpd_count = 0
            self.rpd_reset_time = current_time + 86400
    
    def wait_if_needed(self) -> float:
        """
        Wait if rate limits would be exceeded, return wait time
        
        Returns:
            Time waited in seconds
        """
        wait_time = 0.0
        current_time = time.time()
        
        with self.rpm_lock:
            self._clean_old_requests()
            
            # Check RPM limit
            if len(self.rpm_requests) >= self.rpm_limit:
                # Calculate wait time until oldest request is 1 minute old
                oldest_request = self.rpm_requests[0]
                wait_until = oldest_request + 60
                wait_time = max(0, wait_until - current_time)
                
                if wait_time > 0:
                    self.rate_limit_hits += 1
                    time.sleep(wait_time)
                    self.total_wait_time += wait_time
                    # Re-clean after waiting
                    self._clean_old_requests()
        
        with self.rpd_lock:
            self._reset_daily_limit_if_needed()
            
            # Check RPD limit
            if self.rpd_count >= self.rpd_limit:
                # Calculate wait time until daily reset
                wait_until = self.rpd_reset_time
                wait_time = max(wait_time, wait_until - current_time)
                
                if wait_time > 0:
                    self.rate_limit_hits += 1
                    time.sleep(wait_time)
                    self.total_wait_time += wait_time
                    # Reset after waiting
                    self._reset_daily_limit_if_needed()
        
        return wait_time
    
    def record_request(self):
        """Record that a request was made and save stats"""
        current_time = time.time()
        
        with self.rpm_lock:
            self.rpm_requests.append(current_time)
        
        with self.rpd_lock:
            self._reset_daily_limit_if_needed()
            self.rpd_count += 1
        
        self.total_requests += 1
        
        # Save stats after each request
        if self.stats_file:
            self.save_stats()
    
    def get_stats(self) -> dict:
        """Get rate limiter statistics"""
        with self.rpm_lock:
            self._clean_old_requests()
            current_rpm = len(self.rpm_requests)
        
        with self.rpd_lock:
            self._reset_daily_limit_if_needed()
            current_rpd = self.rpd_count
        
        return {
            "total_requests": self.total_requests,
            "current_rpm": current_rpm,
            "rpm_limit": self.rpm_limit,
            "current_rpd": current_rpd,
            "rpd_limit": self.rpd_limit,
            "rate_limit_hits": self.rate_limit_hits,
            "total_wait_time": self.total_wait_time,
            "rpd_reset_in_hours": (self.rpd_reset_time - time.time()) / 3600
        }
    
    def can_make_request(self) -> bool:
        """Check if a request can be made without waiting"""
        with self.rpm_lock:
            self._clean_old_requests()
            if len(self.rpm_requests) >= self.rpm_limit:
                return False
        
        with self.rpd_lock:
            self._reset_daily_limit_if_needed()
            if self.rpd_count >= self.rpd_limit:
                return False
        
        return True
    
    def save_stats(self):
        """Save current stats to JSON file"""
        if not self.stats_file:
            return
        
        try:
            stats = self.get_stats()
            # Add additional metadata
            stats_data = {
                "rpm_limit": self.rpm_limit,
                "rpd_limit": self.rpd_limit,
                "rpd_reset_timestamp": self.rpd_reset_time,
                "last_updated": time.time(),
                "stats": stats
            }
            
            stats_path = Path(self.stats_file)
            stats_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(stats_path, 'w', encoding='utf-8') as f:
                json.dump(stats_data, f, indent=2)
        except Exception as e:
            # Don't fail if stats can't be saved
            print(f"  ⚠ Warning: Could not save rate limit stats: {e}")
    
    def load_stats(self):
        """Load persisted stats from JSON file"""
        if not self.stats_file:
            return
        
        stats_path = Path(self.stats_file)
        if not stats_path.exists():
            return
        
        try:
            with open(stats_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Restore daily counter and reset time
            current_time = time.time()
            rpd_reset_timestamp = data.get("rpd_reset_timestamp", current_time + 86400)
            
            # If reset time has passed, don't restore the count
            if current_time < rpd_reset_timestamp:
                self.rpd_count = data.get("stats", {}).get("current_rpd", 0)
                self.rpd_reset_time = rpd_reset_timestamp
            else:
                # Reset time has passed, reset counter
                self.rpd_count = 0
                self.rpd_reset_time = current_time + 86400
            
            # Restore statistics
            stats = data.get("stats", {})
            self.total_requests = stats.get("total_requests", 0)
            self.rate_limit_hits = stats.get("rate_limit_hits", 0)
            self.total_wait_time = stats.get("total_wait_time", 0.0)
            
            # Note: We don't restore rpm_requests as they're time-sensitive
            # The sliding window will rebuild naturally
            
        except Exception as e:
            # Don't fail if stats can't be loaded
            print(f"  ⚠ Warning: Could not load rate limit stats: {e}")


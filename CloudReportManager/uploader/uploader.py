import csv
import json
import time
import argparse
import logging
import requests
from datetime import datetime
from typing import List, Dict, Any
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
API_URL = "http://localhost:8000/api/ingest"
API_KEY = "super-secret-key"
BATCH_SIZE = 50

def get_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["POST"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session

def map_row(row: Dict[str, str]) -> Dict[str, Any]:
    """
    Maps CSV columns to API fields. 
    Expects columns: timestamp, source, temperature, pressure, energy, material, cycle_time, status
    """
    return {
        "ts": row.get("timestamp"),
        "source": row.get("source", "Unknown"),
        "temperature": float(row["temperature"]) if row.get("temperature") else None,
        "pressure": float(row["pressure"]) if row.get("pressure") else None,
        "energy": float(row["energy"]) if row.get("energy") else None,
        "material": float(row["material"]) if row.get("material") else None,
        "cycle_time": float(row["cycle_time"]) if row.get("cycle_time") else None,
        "payload": {"status": row.get("status", "N/A")}
    }

def upload_batch(session: requests.Session, batch: List[Dict[str, Any]]):
    headers = {
        "X-API-KEY": API_KEY,
        "Content-Type": "application/json"
    }
    try:
        response = session.post(API_URL, json=batch, headers=headers, timeout=10)
        response.raise_for_status()
        result = response.json()
        logger.info(f"Successfully uploaded {result['inserted_count']} rows.")
        if result['rejected_rows']:
            logger.warning(f"Rejected {len(result['rejected_rows'])} rows.")
            for rejected in result['rejected_rows']:
                logger.debug(f"Reason: {rejected['reason']} | Row: {rejected['row']}")
    except Exception as e:
        logger.error(f"Failed to upload batch: {e}")

def process_file(file_path: str, start_line: int = 0) -> int:
    session = get_session()
    last_processed_line = start_line
    
    try:
        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            batch = []
            
            # Skip handled lines
            current_line = 0
            for row in reader:
                current_line += 1
                if current_line <= start_line:
                    continue
                
                try:
                    mapped = map_row(row)
                    batch.append(mapped)
                except Exception as e:
                    logger.error(f"Mapping error at line {current_line + 1}: {e}")
                
                if len(batch) >= BATCH_SIZE:
                    upload_batch(session, batch)
                    batch = []
                
                last_processed_line = current_line
            
            if batch:
                upload_batch(session, batch)
                
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
    except Exception as e:
        logger.error(f"Error processing file: {e}")
        
    return last_processed_line

def main():
    parser = argparse.ArgumentParser(description="CloudReportManager CSV Uploader")
    parser.add_argument("csv_path", help="Path to the CSV file")
    parser.add_argument("--watch", action="store_true", help="Watch file for new entries")
    parser.add_argument("--poll-interval", type=int, default=5, help="Polling interval in seconds (default: 5)")
    args = parser.parse_args()

    logger.info(f"Starting uploader for: {args.csv_path}")
    
    last_line = process_file(args.csv_path)
    
    if args.watch:
        logger.info("Watch mode enabled. Waiting for new rows...")
        while True:
            try:
                time.sleep(args.poll_interval)
                last_line = process_file(args.csv_path, start_line=last_line)
            except KeyboardInterrupt:
                logger.info("Uploader stopped by user.")
                break
            except Exception as e:
                logger.error(f"Watch mode error: {e}")

if __name__ == "__main__":
    main()

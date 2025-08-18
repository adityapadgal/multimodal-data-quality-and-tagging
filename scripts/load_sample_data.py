#!/usr/bin/env python3
"""
Load sample data into DataEngine for testing and demonstration
"""

import asyncio
import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import httpx


# Sample data templates
LOCATIONS = ["sunnyvale", "palo_alto", "mountain_view", "san_jose", "fremont"]
DRIVING_CONDITIONS = ["sunny", "rain", "fog", "snow", "cloudy"]
WEATHER_CONDITIONS = ["clear", "cloudy", "rainy", "foggy", "snowy"]
TIME_OF_DAY = ["morning", "afternoon", "evening", "night"]
FILE_TYPES = ["pcd", "las", "ply", "jpg", "png", "mp4"]
SOURCE_SYSTEMS = ["vehicle_001", "vehicle_002", "vehicle_003", "simulator_001"]


def generate_sample_metadata(dataset_id: str, count: int) -> List[Dict[str, Any]]:
    """Generate sample metadata records"""
    records = []
    
    for i in range(count):
        # Generate realistic sensor data
        lidar_points = random.randint(100000, 1800000)
        gps_accuracy = round(random.uniform(0.5, 8.0), 2)
        speed_kmh = round(random.uniform(0, 120), 1)
        temperature_c = round(random.uniform(-10, 45), 1)
        
        # Choose consistent conditions
        driving_condition = random.choice(DRIVING_CONDITIONS)
        weather = WEATHER_CONDITIONS[DRIVING_CONDITIONS.index(driving_condition)]
        
        record = {
            "dataset_id": dataset_id,
            "file_path": f"/data/{dataset_id}/sensors/{random.choice(FILE_TYPES)}_{i:06d}.{random.choice(FILE_TYPES)}",
            "file_size_bytes": random.randint(500000, 50000000),
            "file_type": random.choice(FILE_TYPES),
            "tags": {
                "driving_condition": driving_condition,
                "location": random.choice(LOCATIONS),
                "weather": weather,
                "time_of_day": random.choice(TIME_OF_DAY),
                "vehicle_id": f"vehicle_{random.randint(1, 10):03d}",
                "route_id": f"route_{random.randint(1, 50):03d}",
                "scenario": random.choice(["highway", "urban", "suburban", "parking"]),
                "data_quality": random.choice(["high", "medium", "low"])
            },
            "sensor_data": {
                "lidar_points": lidar_points,
                "camera_resolution": random.choice(["1920x1080", "2560x1440", "3840x2160"]),
                "gps_accuracy": gps_accuracy,
                "speed_kmh": speed_kmh,
                "temperature_c": temperature_c,
                "humidity_percent": random.randint(20, 90),
                "camera_iso": random.randint(100, 3200),
                "visibility_meters": random.randint(50, 10000) if weather in ["foggy", "rainy"] else random.randint(1000, 15000)
            },
            "source_system": random.choice(SOURCE_SYSTEMS),
            "ingestion_batch_id": f"batch_{datetime.now().strftime('%Y%m%d')}_{random.randint(1, 100):03d}"
        }
        
        # Add some intentional quality issues for testing
        if random.random() < 0.1:  # 10% chance of quality issues
            if random.random() < 0.5:
                # Missing required tag
                del record["tags"]["driving_condition"]
            else:
                # Invalid sensor data
                record["sensor_data"]["lidar_points"] = random.randint(1000, 5000)  # Below threshold
        
        records.append(record)
    
    return records


async def upload_data(api_url: str, records: List[Dict[str, Any]], batch_size: int = 50):
    """Upload data to DataEngine API"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        total_uploaded = 0
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            
            try:
                print(f"Uploading batch {i//batch_size + 1} ({len(batch)} records)...")
                
                if len(batch) == 1:
                    response = await client.post(f"{api_url}/api/v1/metadata/", json=batch[0])
                else:
                    response = await client.post(f"{api_url}/api/v1/metadata/batch", json=batch)
                
                response.raise_for_status()
                total_uploaded += len(batch)
                print(f"✅ Batch uploaded successfully. Total: {total_uploaded}")
                
            except httpx.HTTPError as e:
                print(f"❌ Error uploading batch: {e}")
                continue
        
        print(f"\n🎉 Upload complete! Total records uploaded: {total_uploaded}")


async def main():
    """Main function to load sample data"""
    api_url = "http://localhost:8000"
    
    print("🚀 DataEngine Sample Data Loader")
    print("=" * 40)
    
    # Check if API is available
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{api_url}/health")
            response.raise_for_status()
            print("✅ DataEngine API is available")
    except httpx.HTTPError:
        print("❌ DataEngine API is not available. Please start the service first.")
        return
    
    # Generate sample datasets
    datasets = [
        {"id": "autonomous_vehicle_dataset_001", "count": 100, "description": "Highway driving data"},
        {"id": "urban_driving_dataset_002", "count": 75, "description": "City driving scenarios"},
        {"id": "weather_conditions_dataset_003", "count": 50, "description": "Various weather conditions"},
        {"id": "parking_scenarios_dataset_004", "count": 30, "description": "Parking lot scenarios"},
        {"id": "night_driving_dataset_005", "count": 40, "description": "Night driving data"}
    ]
    
    for dataset in datasets:
        print(f"\n📊 Generating {dataset['count']} records for {dataset['id']}")
        print(f"   Description: {dataset['description']}")
        
        records = generate_sample_metadata(dataset["id"], dataset["count"])
        
        # Save to file for reference
        filename = f"sample_data_{dataset['id']}.json"
        with open(filename, 'w') as f:
            json.dump(records, f, indent=2, default=str)
        print(f"💾 Sample data saved to {filename}")
        
        # Upload to API
        await upload_data(api_url, records)
    
    print("\n🎯 Sample data loading complete!")
    print("\nYou can now:")
    print("  • View the data at http://localhost:8000/docs")
    print("  • Query data using the CLI: dataengine query --tags 'driving_condition:sunny'")
    print("  • Generate quality reports: dataengine report autonomous_vehicle_dataset_001")


if __name__ == "__main__":
    asyncio.run(main())

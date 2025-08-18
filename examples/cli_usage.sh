#!/bin/bash

# DataEngine CLI Usage Examples
# This script demonstrates various CLI operations

echo "🚀 DataEngine CLI Usage Examples"
echo "================================="

# Configuration
echo "📋 1. Configure CLI"
dataengine config --api-url http://localhost:8000
dataengine config --show

echo ""
echo "📤 2. Upload sample data"
# Upload single file
dataengine upload --file examples/sample_metadata.json --batch-size 10

echo ""
echo "🔍 3. Query examples"

# Simple queries
echo "Query by driving condition:"
dataengine query --tags "driving_condition:sunny" --limit 5 --output table

echo ""
echo "Query rainy weather data:"
dataengine query --tags "driving_condition:rain,weather:rainy" --limit 3 --output json

echo ""
echo "Query by dataset:"
dataengine query --dataset "autonomous_vehicle_highway_001" --output csv --file highway_data.csv

echo ""
echo "Query with quality threshold:"
dataengine query --quality 0.8 --limit 10 --output table

echo ""
echo "📊 4. Statistics"
# Get tag statistics
dataengine stats

# Get dataset-specific statistics
dataengine stats --dataset "autonomous_vehicle_highway_001"

echo ""
echo "🔍 5. Validation"
# Validate specific dataset
dataengine validate autonomous_vehicle_highway_001 --wait

# Validate multiple datasets
for dataset in "autonomous_vehicle_urban_002" "weather_conditions_dataset_004" "night_driving_dataset_005"
do
    echo "Validating $dataset..."
    dataengine validate "$dataset"
done

echo ""
echo "📈 6. Quality Reports"
# Generate console report
dataengine report autonomous_vehicle_highway_001

# Generate JSON report
dataengine report autonomous_vehicle_urban_002 --format json --file urban_report.json

# Generate HTML report
dataengine report weather_conditions_dataset_004 --format html --file weather_report.html

echo ""
echo "🔄 7. Advanced Query Examples"

# Complex tag combinations
echo "Highway data in sunny conditions:"
dataengine query --tags "scenario:highway,driving_condition:sunny" --output table

echo ""
echo "Urban data with high traffic:"
dataengine query --tags "scenario:urban,traffic_density:high" --limit 5 --output json

echo ""
echo "Night driving data:"
dataengine query --tags "time_of_day:night" --output table

echo ""
echo "Construction zone data:"
dataengine query --tags "scenario:construction" --output json

echo ""
echo "📋 8. Data Export Examples"

# Export all sunny weather data to CSV
dataengine query --tags "driving_condition:sunny" --output csv --file sunny_weather_data.csv

# Export high-quality data to JSON
dataengine query --tags "data_quality:high" --output json --file high_quality_data.json

# Export specific location data
dataengine query --tags "location:highway_101_sunnyvale" --output csv --file highway_101_data.csv

echo ""
echo "🎯 9. Batch Operations"

# Create a batch query script
cat > batch_queries.sh << 'EOF'
#!/bin/bash
echo "Running batch queries..."

# Query each scenario type
for scenario in "highway" "urban" "parking" "construction"
do
    echo "Querying $scenario data..."
    dataengine query --tags "scenario:$scenario" --output csv --file "${scenario}_data.csv"
done

# Query each weather condition
for weather in "sunny" "rain" "fog"
do
    echo "Querying $weather weather data..."
    dataengine query --tags "driving_condition:$weather" --output json --file "${weather}_weather.json"
done
EOF

chmod +x batch_queries.sh
echo "Created batch_queries.sh for batch operations"

echo ""
echo "🔧 10. Troubleshooting Commands"

# Check API connectivity
echo "Testing API connectivity:"
curl -s http://localhost:8000/health | jq .

# Check CLI configuration
echo "Current CLI configuration:"
dataengine config --show

# Test with minimal query
echo "Testing minimal query:"
dataengine query --limit 1 --output json

echo ""
echo "✅ CLI Examples Complete!"
echo ""
echo "📚 Additional Resources:"
echo "  • API Documentation: http://localhost:8000/docs"
echo "  • CLI Help: dataengine --help"
echo "  • Query Help: dataengine query --help"
echo "  • Report Help: dataengine report --help"
echo ""
echo "🎉 Happy querying with DataEngine!"

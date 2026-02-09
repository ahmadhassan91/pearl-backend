#!/bin/bash
# =============================================================================
# Synthea Synthetic Patient Data Generator
# =============================================================================
# This script downloads and runs Synthea to generate synthetic patient data
# for the CITE Drop-Off Prediction PoC.
#
# Usage: bash scripts/generate_synthea.sh [num_patients]
# Default: 1000 patients (use smaller for testing, larger for training)
# =============================================================================

set -e

# Configuration
NUM_PATIENTS=${1:-1000}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DATA_DIR="$PROJECT_ROOT/data/raw/synthea"
SYNTHEA_DIR="$PROJECT_ROOT/.synthea"
SYNTHEA_VERSION="v3.2.0"

echo "=============================================="
echo "  Synthea Data Generation"
echo "=============================================="
echo "  Patients to generate: $NUM_PATIENTS"
echo "  Output directory: $DATA_DIR"
echo "=============================================="

# Check for Java
if ! command -v java &> /dev/null; then
    echo "ERROR: Java is required to run Synthea."
    echo "Please install Java 11 or higher."
    echo "  macOS: brew install openjdk@11"
    echo "  Ubuntu: sudo apt install openjdk-11-jdk"
    exit 1
fi

# Create directories
mkdir -p "$DATA_DIR"
mkdir -p "$SYNTHEA_DIR"

# Download Synthea if not present
if [ ! -f "$SYNTHEA_DIR/synthea-with-dependencies.jar" ]; then
    echo "Downloading Synthea $SYNTHEA_VERSION..."
    
    # Download the release
    SYNTHEA_URL="https://github.com/synthetichealth/synthea/releases/download/${SYNTHEA_VERSION}/synthea-with-dependencies.jar"
    
    curl -L -o "$SYNTHEA_DIR/synthea-with-dependencies.jar" "$SYNTHEA_URL"
    
    if [ ! -f "$SYNTHEA_DIR/synthea-with-dependencies.jar" ]; then
        echo "Failed to download Synthea. Trying alternative method..."
        
        # Alternative: Clone and build
        if [ ! -d "$SYNTHEA_DIR/synthea-repo" ]; then
            git clone https://github.com/synthetichealth/synthea.git "$SYNTHEA_DIR/synthea-repo"
        fi
        
        cd "$SYNTHEA_DIR/synthea-repo"
        ./gradlew build -x test
        cp build/libs/synthea-with-dependencies.jar "$SYNTHEA_DIR/"
        cd "$PROJECT_ROOT"
    fi
    
    echo "Synthea downloaded successfully."
else
    echo "Synthea already downloaded."
fi

# Create Synthea config to output CSV
CONFIG_FILE="$SYNTHEA_DIR/synthea.properties"
cat > "$CONFIG_FILE" << EOF
# Synthea configuration for CITE PoC
exporter.csv.export = true
exporter.fhir.export = false
exporter.ccda.export = false
exporter.hospital.fhir.export = false
exporter.practitioner.fhir.export = false

# Output settings
exporter.baseDirectory = $DATA_DIR
exporter.use_uuid_filenames = false
exporter.subfolders_by_id_substring = false

# Population settings
generate.demographics.default_file = geography/demographics.csv
generate.geography.country_code = US
generate.geography.state = Massachusetts

# Seed for reproducibility
generate.seed = 42

# Include clinical trial module
generate.only_alive_patients = true

# Date range - simulate recent data
generate.start_date = 2020-01-01
generate.end_date = 2024-12-31
EOF

echo "Running Synthea to generate $NUM_PATIENTS patients..."
echo "This may take a few minutes..."

# Run Synthea
cd "$SYNTHEA_DIR"
java -jar synthea-with-dependencies.jar \
    -p "$NUM_PATIENTS" \
    --exporter.csv.export true \
    --exporter.fhir.export false \
    --exporter.ccda.export false \
    --exporter.baseDirectory "$DATA_DIR" \
    -s 42 \
    Massachusetts

echo ""
echo "=============================================="
echo "  Synthea Generation Complete"
echo "=============================================="

# List generated files
echo "Generated files:"
if [ -d "$DATA_DIR/csv" ]; then
    ls -la "$DATA_DIR/csv/"
    
    # Count records
    echo ""
    echo "Record counts:"
    for file in "$DATA_DIR/csv"/*.csv; do
        if [ -f "$file" ]; then
            count=$(wc -l < "$file")
            echo "  $(basename "$file"): $((count - 1)) records"
        fi
    done
else
    echo "Warning: CSV directory not found. Checking for output..."
    ls -la "$DATA_DIR/"
fi

echo ""
echo "Next step: Run 'python scripts/build_poc_dataset.py' to transform data."

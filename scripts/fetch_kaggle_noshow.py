#!/usr/bin/env python3
"""
Kaggle No-Show Appointments Dataset Fetcher
============================================

Downloads the "Medical Appointment No Shows" dataset from Kaggle.
This dataset can be used as an optional proxy dataset for training.

Dataset: https://www.kaggle.com/datasets/joniarroba/noshowappointments

Requirements:
    - Kaggle API credentials configured (~/.kaggle/kaggle.json)
    - kaggle Python package installed

Usage:
    python scripts/fetch_kaggle_noshow.py
"""

import os
import sys
import zipfile
from pathlib import Path


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def check_kaggle_credentials() -> bool:
    """Check if Kaggle credentials are configured."""
    kaggle_json = Path.home() / '.kaggle' / 'kaggle.json'
    
    # Also check environment variables
    has_env_creds = bool(
        os.environ.get('KAGGLE_USERNAME') and 
        os.environ.get('KAGGLE_KEY')
    )
    
    return kaggle_json.exists() or has_env_creds


def print_kaggle_setup_instructions():
    """Print instructions for setting up Kaggle credentials."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      KAGGLE CREDENTIALS NOT FOUND                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  To download Kaggle datasets, you need to configure your credentials:       ║
║                                                                              ║
║  Option 1: Kaggle API Token File                                            ║
║  ─────────────────────────────────                                           ║
║  1. Go to https://www.kaggle.com/account                                     ║
║  2. Click "Create New Token" under API section                               ║
║  3. This downloads kaggle.json                                               ║
║  4. Move it to: ~/.kaggle/kaggle.json                                        ║
║  5. Set permissions: chmod 600 ~/.kaggle/kaggle.json                         ║
║                                                                              ║
║  Option 2: Environment Variables                                             ║
║  ────────────────────────────────                                            ║
║  export KAGGLE_USERNAME=your_username                                        ║
║  export KAGGLE_KEY=your_api_key                                              ║
║                                                                              ║
║  After setup, run this script again.                                         ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")


def download_dataset(output_dir: Path) -> bool:
    """
    Download the no-show appointments dataset from Kaggle.
    
    Returns True if successful, False otherwise.
    """
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        print("ERROR: kaggle package not installed.")
        print("Install with: pip install kaggle")
        return False
    
    try:
        api = KaggleApi()
        api.authenticate()
    except Exception as e:
        print(f"ERROR: Failed to authenticate with Kaggle API: {e}")
        print_kaggle_setup_instructions()
        return False
    
    dataset_name = "joniarroba/noshowappointments"
    
    print(f"Downloading dataset: {dataset_name}")
    print(f"Output directory: {output_dir}")
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        api.dataset_download_files(
            dataset_name,
            path=str(output_dir),
            unzip=True
        )
        print("Download complete!")
        return True
    except Exception as e:
        print(f"ERROR: Failed to download dataset: {e}")
        return False


def verify_and_summarize(output_dir: Path) -> None:
    """Verify the download and print summary statistics."""
    import pandas as pd
    
    # Find CSV files
    csv_files = list(output_dir.glob("*.csv"))
    
    if not csv_files:
        print("WARNING: No CSV files found in output directory.")
        return
    
    print("\nDownloaded files:")
    for f in csv_files:
        size_mb = f.stat().st_size / (1024 * 1024)
        print(f"  {f.name}: {size_mb:.2f} MB")
    
    # Load and summarize main dataset
    main_file = output_dir / "KaggleV2-May-2016.csv"
    if main_file.exists():
        try:
            df = pd.read_csv(main_file)
            
            print(f"\nDataset Summary:")
            print(f"  Total records: {len(df):,}")
            print(f"  Columns: {list(df.columns)}")
            
            if 'No-show' in df.columns:
                noshow_rate = df['No-show'].apply(
                    lambda x: 1 if x == 'Yes' else 0
                ).mean()
                print(f"  No-show rate: {noshow_rate:.1%}")
            
            if 'Gender' in df.columns:
                print(f"  Gender distribution: {df['Gender'].value_counts().to_dict()}")
            
            if 'Age' in df.columns:
                print(f"  Age range: {df['Age'].min()} - {df['Age'].max()}")
                print(f"  Mean age: {df['Age'].mean():.1f}")
        except Exception as e:
            print(f"WARNING: Could not read dataset: {e}")


def main():
    project_root = get_project_root()
    output_dir = project_root / 'data' / 'raw' / 'noshow'
    
    print("=" * 60)
    print("  Kaggle No-Show Appointments Dataset Fetcher")
    print("=" * 60)
    print(f"  Dataset: joniarroba/noshowappointments")
    print(f"  Output:  {output_dir}")
    print("=" * 60)
    print()
    
    # Check credentials
    if not check_kaggle_credentials():
        print_kaggle_setup_instructions()
        print("\nExiting gracefully. This dataset is optional for the PoC.")
        sys.exit(0)
    
    # Download dataset
    success = download_dataset(output_dir)
    
    if success:
        try:
            import pandas as pd
            verify_and_summarize(output_dir)
        except ImportError:
            print("pandas not available for verification")
        
        print()
        print("=" * 60)
        print("  Kaggle dataset download complete!")
        print("=" * 60)
    else:
        print()
        print("Dataset download failed. This is optional for the PoC.")
        print("The primary Synthea dataset will be used instead.")
        sys.exit(0)


if __name__ == '__main__':
    main()

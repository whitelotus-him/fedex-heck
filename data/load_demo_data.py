"""
Quick launcher to load demo data into the database.
Run this before demoing the app.
"""

from data.demo_data_generator import insert_demo_data

if __name__ == "__main__":
    print("=" * 60)
    print("FedEx DCA Platform - Demo Data Loader")
    print("=" * 60)
    print()
    
    insert_demo_data()
    
    print()
    print("=" * 60)
    print("Ready to demo! Run: streamlit run app.py")
    print("=" * 60)

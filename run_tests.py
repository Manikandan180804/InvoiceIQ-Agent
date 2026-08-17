"""
Test Runner Script for Document Data Extractor
Runs unit and integration tests using Python's built-in unittest module.
"""

import unittest
import os
import sys

# Ensure project root is in python path so `src` package is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    print("==========================================")
    print("RUNNING DOCUMENT DATA EXTRACTOR UNIT TESTS")
    print("==========================================\n")
    
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=os.path.join(os.path.dirname(__file__), "tests"), pattern="test_*.py")
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    if result.wasSuccessful():
        print("\nAll tests passed successfully!")
        sys.exit(0)
    else:
        print("\nSome tests failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()

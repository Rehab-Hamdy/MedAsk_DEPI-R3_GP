# # Ingestion tests
# # tests/test_ingestion.py
# import os
# import requests

# def test_upload():
#     url = "http://127.0.0.1:8000/upload_document"
#     files = {"file": open("tests/small-group-teachng.pdf", "rb")}
#     data = {"doc_type": "test"}

#     r = requests.post(url, files=files, data=data)
#     assert r.status_code == 200

# tests/test_ingestion.py
import os
import requests
import time
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

def test_upload_document():
    # Path to the test PDF file
    # test_file = Path("tests/small-group-teachng.pdf")
    test_file = Path("tests/test_error.txt")
    if not test_file.exists():
        raise FileNotFoundError(f"Test file not found at {test_file}")

    # Prepare the request
    url = f"{BASE_URL}/upload_document?doc_type=test"
    
    # Open the file in binary mode
    with open(test_file, "rb") as f:
        # The key should match what the FastAPI endpoint expects
        files = {
            "file": (test_file.name, f, "application/pdf")
        }
        
        try:
            # Send the request with files only, doc_type is in the URL
            response = requests.post(url, files=files)
            
            # Print the response for debugging
            print("\nResponse status code:", response.status_code)
            print("Response content:", response.text)
            
            # Check if the request was successful
            assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
            
            # Parse the response
            result = response.json()
            print("\nUpload successful!")
            print(f"Document ID: {result.get('document_id')}")
            print(f"Number of chunks: {result.get('chunks')}")
            
        except requests.exceptions.RequestException as e:
            print(f"\nRequest failed: {e}")
            raise

if __name__ == "__main__":
    print("Starting document upload test...")
    test_upload_document()
import asyncio
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from llm import OllamaClient

async def test_merged_companies():
    """Test multi-company extraction from merged documents without explicit separators"""
    
    # Sample text with two companies merged together without clear separators
    sample_text = """
    ACME CORPORATION
    123 Main Street, New York, NY 10001
    Invoice #: INV-2024-001
    Date: 2024-01-15
    
    Bill To:
    Global Tech Inc
    456 Oak Avenue, Boston, MA 02108
    
    Items:
    1. Software License - $1,200.00
    2. Support Services - $300.00
    
    Subtotal: $1,500.00
    Tax: $150.00
    Total: $1,650.00
    
    BETA ENTERPRISES
    789 Pine Road, San Francisco, CA 94102
    Invoice #: INV-2024-002
    Date: 2024-01-20
    
    Bill To:
    StartUp LLC
    321 Elm Street, Austin, TX 78701
    
    Items:
    1. Hardware Equipment - $2,500.00
    2. Installation Fee - $500.00
    
    Subtotal: $3,000.00
    Tax: $300.00
    Total: $3,300.00
    """
    
    client = OllamaClient()
    
    print("Testing multi-company extraction from merged document...")
    print("=" * 60)
    
    # Test the process_document method
    result = await client.process_document(sample_text)
    
    print(f"Schema type: {result['schema']['type']}")
    print(f"Number of companies extracted: {len(result['data'])}")
    print()
    
    for i, company in enumerate(result['data'], 1):
        print(f"Company {i}: {company.get('company', 'Unknown')}")
        if 'header' in company:
            header = company['header']
            invoice = header.get('invoice_number', 'N/A')
            date = header.get('date', 'N/A')
            total = header.get('total_amount', 'N/A')
            print(f"  Invoice #: {invoice}")
            print(f"  Date: {date}")
            print(f"  Total: ${total}")
        if 'items' in company:
            print(f"  Items: {len(company['items'])}")
        print()
    
    print("Test completed!")

if __name__ == "__main__":
    asyncio.run(test_merged_companies())

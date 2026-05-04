import asyncio
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from llm import OllamaClient

async def test_multi_company():
    """Test the multi-company extraction functionality"""
    
    # HARDEST TEST CASE: Multiple companies with various challenging scenarios
    sample_text = """
    INVOICE PROCESSING REPORT - Q1 2024
    
    ACME CORPORATION
    123 Main Street, New York, NY 10001
    Phone: (212) 555-0100
    Tax ID: 12-3456789
    
    Invoice #: INV-2024-001
    Date: January 15, 2024
    PO #: PO-98765
    
    Bill To:
    Global Tech Inc
    Attn: John Smith
    456 Oak Avenue, Boston, MA 02108
    
    Line Items:
    1. Software License (Perpetual) - $1,200.00
    2. Annual Support Services - $300.00
    3. Training Package (10 hours) - $500.00
    
    Subtotal: $2,000.00
    Sales Tax (8.25%): $165.00
    Total Due: $2,165.00
    Payment Terms: Net 30
    
    ---
    
    TECHNOSOLUTIONS INC
    789 Innovation Drive, Palo Alto, CA 94301
    Tel: (650) 555-0200
    Federal ID: 98-7654321
    
    Invoice #: TS-2024-045
    Date: 01/20/2024
    Reference: PROJ-2024-001
    
    Client Information:
    DataFlow Systems LLC
    Contact: Sarah Johnson
    321 Elm Street, Austin, TX 78701
    
    Services Rendered:
    • Cloud Infrastructure Setup - $3,500.00
    • Data Migration Services - $1,200.00
    • 24/7 Support (3 months) - $900.00
    
    Subtotal: $5,600.00
    State Tax (CA 9.5%): $532.00
    Total Amount: $6,132.00
    Due by: February 19, 2024
    
    ---
    
    NEXGEN ENTERPRISES
    1000 Future Boulevard, Seattle, WA 98101
    Phone: (206) 555-0300
    EIN: 45-6789012
    
    Invoice #: NG-2024-789
    Date: January 25, 2024
    Contract: CONT-2024-XYZ
    
    Billing Address:
    StartupVentures Corp
    c/o Michael Davis
    555 Tech Park Drive, Denver, CO 80202
    
    Product Details:
    Item #001 - AI Analytics Platform - $4,200.00
    Item #002 - Integration Services - $800.00
    Item #003 - Premium Support - $600.00
    
    Subtotal: $5,600.00
    Local Tax (WA 10.1%): $565.60
    Grand Total: $6,165.60
    Payment Method: Wire Transfer
    
    ---
    
    DIGITAL DYNAMICS LLC
    2500 Silicon Valley Way, San Jose, CA 95131
    (408) 555-0400
    Tax ID: 33-4455667
    
    Invoice #: DD-2024-123
    Date: 1/30/2024
    Project ID: PD-2024-ABC
    
    Bill To:
    CloudTech Solutions Inc
    Attention: Emily Chen
      888 Commerce Street, Chicago, IL 60601
    
    Order Summary:
    1. Enterprise Software Suite - $3,000.00
    2. Custom Development (40 hrs) - $6,000.00
    3. Hosting & Maintenance - $1,200.00
    
    Subtotal: $10,200.00
    Tax (IL 6.25%): $637.50
    Total Invoice: $10,837.50
    Payment Due: 02/29/2024
    
    End of Report
    """
    
    client = OllamaClient()
    
    print("Testing multi-company extraction...")
    print("=" * 50)
    
    # Test the process_document method
    result = await client.process_document(sample_text)
    
    print(f"Schema type: {result['schema']['type']}")
    print(f"Number of companies extracted: {len(result['data'])}")
    print()
    
    for i, company in enumerate(result['data']):
        print(f"Company {i+1}: {company.get('company', 'Unknown')}")
        print(f"  Invoice #: {company.get('header', {}).get('invoice_number', 'N/A')}")
        print(f"  Date: {company.get('header', {}).get('date', 'N/A')}")
        print(f"  Total: ${company.get('header', {}).get('total_amount', 0)}")
        print(f"  Items: {len(company.get('items', []))}")
        print()
    
    print("Test completed!")

if __name__ == "__main__":
    asyncio.run(test_multi_company())

import logging
from cloud_lens.discovery.billing import CostScanner
from cloud_lens.schema.formatter import MarkdownFormatter

logging.basicConfig(level=logging.INFO)

def test_cost_explorer():
    print("Fetching AWS Billing Data from Cost Explorer (M-T-D)...")
    scanner = CostScanner()
    raw_data = scanner.get_monthly_costs()
    
    markdown_report = MarkdownFormatter.format_billing_report(raw_data)
    print("\n" + markdown_report)

if __name__ == "__main__":
    test_cost_explorer()

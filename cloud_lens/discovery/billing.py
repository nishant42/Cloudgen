import datetime
import logging
from typing import Dict
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class CostScanner:
    """
    Retrieves real billing data from AWS Cost Explorer.
    """
    def __init__(self):
        self.client = boto3.client('ce', region_name='us-east-1')

    def get_monthly_costs(self) -> Dict:
        """
        Fetches Unblended and NetUnblended costs from the 1st of the current month until today.
        Also makes a second secondary query to check for active Credits.
        """
        today = datetime.date.today()
        start_date = today.replace(day=1)
        if today == start_date:
            start_date = today - datetime.timedelta(days=30)
        end_date = today + datetime.timedelta(days=1)
        
        try:
            # Primary Call: Fetch 'Sticker Price' (Unblended) and 'After-Credit Price' (NetUnblended)
            response = self.client.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Granularity='MONTHLY',
                Metrics=['UnblendedCost', 'NetUnblendedCost'],
                GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
            )
            
            # Second API Call: ListCredits (RecordType: Credit)
            try:
                credits_response = self.client.get_cost_and_usage(
                    TimePeriod={
                        'Start': start_date.strftime('%Y-%m-%d'),
                        'End': end_date.strftime('%Y-%m-%d')
                    },
                    Granularity='MONTHLY',
                    Metrics=['UnblendedCost'],
                    Filter={'Dimensions': {'Key': 'RECORD_TYPE', 'Values': ['Credit']}}
                )
                response['Credits'] = credits_response
            except Exception as e:
                logger.warning(f"Failed to fetch credits list: {e}")
                
            return response
            
        except ClientError as e:
            logger.error(f"Failed to fetch AWS Cost Explorer data: {e}")
            error_code = e.response.get('Error', {}).get('Code', '')
            if 'AccessDeniedException' in error_code or 'DataUnavailableException' in error_code:
                return {"Error": "AccessDenied", "Message": str(e)}
            return {}

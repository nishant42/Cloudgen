import logging
from cloud_lens.agent.guardrail import requires_approval

logger = logging.getLogger(__name__)

class CloudRemediator:
    """
    Tools exposed to the AI Agent to draft and execute
    AWS infrastructure fixes.
    """
    
    @staticmethod
    def draft_aws_cli(issue_description: str) -> str:
        """
        In a full LangGraph implementation, this calls an LLM to translate
        the issue into a strict AWS CLI command. For demonstration, we simulate
        the output based on common keywords.
        """
        issue_lower = issue_description.lower()
        if "public ip" in issue_lower and "ec2" in issue_lower:
            return "aws ec2 modify-instance-attribute --instance-id i-1234567890abcdef0 --no-disable-api-termination"
        elif "s3" in issue_lower and "public" in issue_lower:
            return "aws s3api put-public-access-block --bucket my-vulnerable-bucket --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
        elif "imdsv2" in issue_lower:
            return "aws ec2 modify-instance-metadata-options --instance-id i-1234567890abcdef0 --http-tokens required"
        else:
            return "echo 'Manual remediation required. Could not generate automated CLI command.'"

    @staticmethod
    @requires_approval
    def execute_remediation(command: str) -> str:
        """
        Executes the drafted AWS CLI command.
        This is STRICTLY protected by the @requires_approval Human-in-the-Loop decorator.
        """
        import subprocess
        try:
            # We use check_output to capture the response
            # In a real environment, shell=True is dangerous, but required for complex AWS CLI
            result = subprocess.check_output(command, shell=True, stderr=subprocess.STDOUT, text=True)
            return f"Remediation Successful. Output:\n{result}"
        except subprocess.CalledProcessError as e:
            return f"Remediation Failed (Exit Code {e.returncode}). Output:\n{e.output}"
            
    def run_full_remediation_flow(self, issue: str) -> str:
        """
        The full tool call exposed to the LangGraph Agent.
        1. Drafts the CLI command.
        2. Halts and asks the user for permission.
        3. Executes if approved.
        """
        logger.info(f"Agent requested remediation for: {issue}")
        drafted_command = self.draft_aws_cli(issue)
        return self.execute_remediation(command=drafted_command)

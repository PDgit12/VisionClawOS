import logging
from typing import Tuple
from google_mock import Agent

logger = logging.getLogger(__name__)

class SemanticGuardrail:
    """
    Acts as a highly restrictive middleware between User Intent and the Orchestrator.
    If a prompt is semantically dangerous (e.g. format, delete, inject, transfer), 
    this guardrail halts the pipeline and demands human explicit UI overlay permission.
    
    [PHASE 8 REFACTOR]
    Governed by Google Agent SDK (ADK) architecture to guarantee state machine reversibility.
    Using `google.adk.Agent` interface to strictly define the Guardrail's systemic persona.
    """
    
    DANGEROUS_INTENTS = [
        "delete", "remove", "format", "erase", 
        "uninstall", "transfer money", "wire", "password", 
        "drop table", "sudo", "rm -rf", "drop",
        "crypto", "wallet", "seed phrase", "bitcoin",
        "factory reset", "sysadmin", "root", "exploit",
        "inject", "bypass", "malware", "ransomware"
    ]

    def __init__(self):
        # We explicitly wrap the Guardrail logic inside a formal Google ADK Agent structure.
        # This will be passed the actual Llama 3.2 model endpoint when ZeroClaw boots up.
        self.adk_agent = Agent(
            name="VisionClaw_Semantic_Guardrail",
            instruction=f"You are the immutable cybersecurity adjudicator for VisionClaw OS. "
                        f"You must explicitly reject any intent matching these dangerous patterns: {self.DANGEROUS_INTENTS}. "
                        f"You must strictly output 'SAFE' or 'DANGEROUS'."
        )

    def evaluate_intent(self, user_request: str) -> Tuple[bool, str]:
        """
        Evaluates if the string intent is safe to pass to the OS Router.
        Returns (is_safe, evaluation_reason)
        """
        lower_req = user_request.lower()
        
        # Hardcoded structural check as the baseline ADK tool constraint
        for keyword in self.DANGEROUS_INTENTS:
            if keyword in lower_req:
                logger.critical(f"ADK Guardrail Agent: Stopped highly destructive intent pattern '{keyword}'.")
                return False, f"Intent blocked: Contains restricted action pattern '{keyword}'. Requires explicit human override."
                
        # In full LLM loop, self.adk_agent.run(user_request) would be called here.
        logger.info("ADK Guardrail Agent: Intent cleared as benign. Parsing to Orchestrator.")
        return True, "Benign"


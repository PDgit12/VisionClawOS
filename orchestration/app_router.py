import json
import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)

class AppSelectionRouter:
    """
    The highest level node in the VLA OS Hierarchy (inspired by UFO/ADK).
    Decides if we are in the right app to perform the user request.
    """
    def __init__(self, os_controller):
        self.os_controller = os_controller
        
    def _mock_llm_router_prompt(self, user_request: str, current_app_info: Dict[str, Any]) -> str:
        lower_req = user_request.lower()
        current_app = current_app_info.get('app_name', '').lower()
        
        # Super simple routing behavior for testing
        if "spotify" in lower_req and "spotify" not in current_app:
            return "SWITCH|Spotify"
        if "calculator" in lower_req and "calculator" not in current_app:
            return "SWITCH|Calculator"
        if "chrome" in lower_req and "chrome" not in current_app:
            return "SWITCH|Google Chrome"
            
        return "CONTINUE"

    def route_request(self, user_request: str, current_tree_data: Dict[str, Any]) -> Tuple[bool, str]:
        if not current_tree_data:
            logger.warning("No current UI tree available. Forcing switch/recovery logic.")
            return False, "Failed to determine current state."
            
        decision = self._mock_llm_router_prompt(user_request, current_tree_data)
        
        if decision.strip() == "CONTINUE":
            logger.info("Router Agent: Current application is correct. Proceeding to ActionSelection.")
            return True, "CONTINUE"
            
        elif decision.startswith("SWITCH|"):
            target_app = decision.split("|")[1].strip()
            logger.info(f"Router Agent: Incorrect application. Requesting OS Controller to switch to '{target_app}'.")
            
            # Ideally OS Controller hooks into AppleScript or PyObjC to open the app
            if hasattr(self.os_controller, 'open_app'):
                self.os_controller.open_app(target_app)
            else:
                logger.info(f"(Mock) -> Switched OS focus to {target_app}")
                
            return False, f"Switched to {target_app}. Tree needs refresh."
            
        else:
            logger.error(f"Router Agent returned invalid formats: {decision}")
            return False, "Router Error"

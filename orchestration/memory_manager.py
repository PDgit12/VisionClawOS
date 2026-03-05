import json
import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ExecutionMemoryBank:
    """
    Tier 0 Memory Layer (Inspired by Agent-Lightning and AppAgent).
    Stores proven mappings of Intent -> UI Target. 
    If a user asks for something we already figured out, bypass the VLM/Extraction entirely.
    """
    def __init__(self, memory_file: str = "visionclaw_memory.json"):
        # Store memories in the user's local directory or a specific agent_os directory
        self.memory_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", memory_file))
        self.memory_store = self._load_memory()
        logger.info(f"Memory Bank initialized with {len(self.memory_store)} engraved memories.")

    def _load_memory(self) -> Dict[str, Any]:
        """Loads the JSON memory store from disk."""
        if not os.path.exists(self.memory_path):
            return {}
        try:
            with open(self.memory_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load memory bank: {e}")
            return {}

    def _save_memory(self):
        """Commits the current memory dictionary to disk."""
        try:
            with open(self.memory_path, 'w') as f:
                json.dump(self.memory_store, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to save memory bank: {e}")

    def recall(self, app_context: str, user_intent: str, current_tree_hash: str = None) -> Optional[Dict[str, Any]]:
        """
        Attempts to recall a known operational path for the given intent in the current app.
        
        Args:
            app_context: The name of the currently focused application.
            user_intent: The natural language request.
            current_tree_hash: The structural MD5 hash of the current active UI app topology.
        """
        app_memory = self.memory_store.get(app_context, {})
        # Simple intent matching (can be upgraded to semantic embedding similarity later)
        lower_intent = user_intent.lower()
        
        if lower_intent in app_memory:
            mem = app_memory[lower_intent]
            # If the user provides a hash, we rigorously mandate a topology match
            if current_tree_hash and mem.get("tree_hash") == current_tree_hash:
                logger.info(f"Memory Bank: Recalled exact topology match for intent '{user_intent}' in {app_context}.")
                return mem
            elif not current_tree_hash:
                # Fallback if UI hashing is disabled or unavailable
                logger.info(f"Memory Bank: Recalled fallback coordinates for '{user_intent}' (No topology hash provided).")
                return mem
            else:
                logger.warning(f"Memory Bank: UI Topology changed for '{user_intent}' (Hash Mismatch). Invalidating corrupt memory.")
                self.invalidate(app_context, user_intent)
                
        return None

    def engrave(self, app_context: str, user_intent: str, element_data: Dict[str, Any], tree_hash: str = None):
        """
        Saves a successful action to memory so we never have to compute it again unless the UI Topology changes.
        """
        if app_context not in self.memory_store:
            self.memory_store[app_context] = {}
            
        lower_intent = user_intent.lower()
        self.memory_store[app_context][lower_intent] = {
            "resolved_search_query": element_data.get("search_query", ""),
            "coordinates": element_data.get("click_target", {}),
            "tier_used": element_data.get("source", "native"),
            "ax_path": element_data.get("path", []),
            "tree_hash": tree_hash
        }
        
        self._save_memory()
        logger.info(f"Memory Bank: Engraved successful intent -> '{user_intent}' for rapid recall.")

    def invalidate(self, app_context: str, user_intent: str):
        """
        If a recalled memory fails (e.g. coordinates shifted), strike it from the record.
        """
        lower_intent = user_intent.lower()
        if app_context in self.memory_store and lower_intent in self.memory_store[app_context]:
            del self.memory_store[app_context][lower_intent]
            self._save_memory()
            logger.warning(f"Memory Bank: Invalidated corrupted memory for '{user_intent}'. Will re-compute on next run.")

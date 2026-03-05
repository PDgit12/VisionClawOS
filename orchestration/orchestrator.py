import logging
from typing import Tuple, Dict, Any

from .semantic_guard import SemanticGuardrail
from .lightning_inference import LightningTaskInferencer
from .app_router import AppSelectionRouter
from .action_agent import ActionSelectionAgent
from .memory_manager import ExecutionMemoryBank

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agent_os.ambient_buffer import AmbientPerceptionBuffer
from agent_os.ui_overlay import VisualConfirmationOverlay

logger = logging.getLogger(__name__)

class VisionClawOrchestrator:
    """
    The main Hierarchical Brain of VisionClaw OS.
    Pipes the User Intent through sequentially structured agents to minimize tokens
    and guarantee system stability.
    """
    def __init__(self, unified_core, os_controller, mouse_controller):
        self.unified_core = unified_core
        self.mouse_controller = mouse_controller
        
        # Instantiate the Brain Nodes
        self.guardrail = SemanticGuardrail()
        self.inferencer = LightningTaskInferencer()
        self.router = AppSelectionRouter(os_controller)
        self.action_agent = ActionSelectionAgent(unified_core, mouse_controller)
        self.memory_bank = ExecutionMemoryBank()
        
        # Instantiate Ambient Loop and UI Overlay (Phase 5)
        self.ambient_buffer = AmbientPerceptionBuffer()
        self.visual_overlay = VisualConfirmationOverlay()
        
        # Start the rolling background screen capture
        self.ambient_buffer.start()

    def execute_intent(self, user_intent: str) -> Tuple[bool, str]:
        """
        The Main Pipeline.
        1. Guardrail (Is it safe?)
        2. Router (Are we in the right place?)
        3. Action Agent (Find element -> Coordinate -> Execute)
        """
        logger.info(f"Orchestrator: Received new intent -> '{user_intent}'")
        print("\n[ORCHESTRATOR] 1. Analyzing Semantics & Safety...")

        # -----------------------------------------------------------------
        # STEP 1: SAFETY (Google Agent SDK Guardrail)
        # -----------------------------------------------------------------
        is_safe, guard_message = self.guardrail.evaluate_intent(user_intent)
        if not is_safe:
            logger.critical(f"Orchestrator aborted sequence: {guard_message}")
            print(f"   [HALT] {guard_message}")
            return False, guard_message
            
        print("   [PASS] Intent verified as non-destructive (ADK Safety Check).")

        # -----------------------------------------------------------------
        # STEP 1.5: INFERENCE (Microsoft Agent Lightning Fast-Decomp)
        # -----------------------------------------------------------------
        print("\n[ORCHESTRATOR] 1.5 Booting Lightning Inferencer...")
        atomic_steps = self.inferencer.decompose_intent(user_intent)
        
        overall_success = True
        final_msg = ""
        
        for step_idx, step in enumerate(atomic_steps):
            print(f"\n--- [EXECUTION STEP {step_idx+1}/{len(atomic_steps)}] -> {step['type'].upper()} ---")
            
            # If the Lightning engine deduced this is just a routing step:
            if step["type"] == "route":
                target_app = step["target_app"]
                print(f"   [ROUTING] Agent Lightning inferred prerequisite app shift to: {target_app}")
                # We would normally trigger self.router.route_request here explicitly for the target.
                current_ui_tree = self.unified_core.get_focused_window_tree()
                is_state_correct, route_msg = self.router.route_request(f"open {target_app.lower()}", current_ui_tree or {})
                if not is_state_correct:
                    print(f"   [SWITCH] {route_msg}")
                    print("   [REFRESH] Grabbing new UI tree context after switch.")
                continue

            # It's an action step, proceed to normal Step 2 pipeline
            atomic_intent = step.get("intent", user_intent)

            # -----------------------------------------------------------------
            # STEP 2: ROUTING / APP SELECTION
            # -----------------------------------------------------------------
            print(f"\n[ORCHESTRATOR] 2. Booting AppSelection Router for semantic intent: '{atomic_intent}'...")
            # Get the context of the current screen to give the Router context
            current_ui_tree = self.unified_core.get_focused_window_tree()

            is_state_correct, route_msg = self.router.route_request(atomic_intent, current_ui_tree or {})

            if not is_state_correct:
                # The Router determined we must switch apps. Wait for OS context switch.
                print(f"   [SWITCH] {route_msg}")

                # Re-fetch tree after the app switch
                print("   [REFRESH] Grabbing new UI tree context after switch.")
                current_ui_tree = self.unified_core.get_focused_window_tree()

            # Phase 7: Generate UI Topology Hash for lightning-fast memory lookup
            current_tree_hash = self.unified_core.hash_tree(current_ui_tree or {})

            print("   [PASS] Application context confirmed. Piping to Action Layer.")

            # -----------------------------------------------------------------
            # STEP 3: EXECUTION MEMORY LOOKUP (PHASE 4 & 7)
            # -----------------------------------------------------------------
            app_context = current_ui_tree.get('app_name', 'Unknown') if current_ui_tree else 'Unknown'
            print("\n[ORCHESTRATOR] 3. Checking Execution Memory Bank for UI Topology...")

            recalled_memory = self.memory_bank.recall(app_context, atomic_intent, current_tree_hash)

            if recalled_memory:
                coords = recalled_memory.get('coordinates', {})
                if not coords or 'x' not in coords or 'y' not in coords:
                    print("   [MEMORY WARN] Recalled memory missing valid 'x' and 'y' coordinates.")
                    recalled_memory = None
                else:
                    ax_path = recalled_memory.get('ax_path', [])
                    print(f"   [MEMORY HIT] Fast-tracking to Native Execution. Skipping perception.")

                    # Phase 5: Visual Confirmation even for memory hits
                    is_approved = self.visual_overlay.ask_permission(atomic_intent, int(coords['x']), int(coords['y']))
                    if not is_approved:
                        print("   [HALT] User explicitly denied the action.")
                        overall_success = False
                        final_msg = "User Denied Action."
                        continue

                    # Phase 7: Try Kernel-Level Injection first
                    if ax_path and self.unified_core.inject_native_click(ax_path):
                        print(f"   [SUCCESS] Executed Native AXPress Kernel Injection at {coords} via Memory Topology.")
                    else:
                        print(f"   [WARN] Native Injection missed or blocked. Falling back to Simulated Mouse Click at {coords}")
                        if self.mouse_controller and hasattr(self.mouse_controller, 'move_to'):
                            self.mouse_controller.move_to(coords['x'], coords['y'])
                            if hasattr(self.mouse_controller, 'click'):
                                self.mouse_controller.click()
                        else:
                            print(f"   (Mock) -> Mouse moved to X={coords['x']}, Y={coords['y']} and clicked.")

                    return True, f"Executed targeted click on '{atomic_intent}' via Memory Topology."

            if not recalled_memory:
                print("   [MEMORY MISS] No valid structural topology found. Piping to Action Layer.")

                # -----------------------------------------------------------------
                # STEP 4: ACTION RESOLUTION (FIND & CLICK)
                # -----------------------------------------------------------------
                print("\n[ORCHESTRATOR] 4. Booting ActionSelection Agent...")

                is_executed, action_msg, payload = self.action_agent.execute_action(atomic_intent)

                if is_executed and payload:
                    coords = payload.get("click_target", {})
                    if not coords or 'x' not in coords or 'y' not in coords:
                        print(f"   [FAILED] Resolved action payload missing coordinates: {payload}")
                        overall_success = False
                        final_msg = "Action Payload missing coordinates."
                        break

                    ax_path = payload.get("ax_path", [])

                    # Phase 5: Visual Confirmation before executing the new perception
                    is_approved = self.visual_overlay.ask_permission(atomic_intent, int(coords['x']), int(coords['y']))
                    if not is_approved:
                        print("   [HALT] User explicitly denied the resolved action.")
                        overall_success = False
                        final_msg = "User Denied Action."
                        break

                    print(f"   [SUCCESS] User Approved. \n   -> {action_msg}")

                    # Phase 7: Try Kernel-Level Injection first
                    if ax_path and self.unified_core.inject_native_click(ax_path):
                        print(f"   [SUCCESS] Executed Native AXPress Kernel Injection at {coords}.")
                    else:
                        if self.mouse_controller and hasattr(self.mouse_controller, 'move_to'):
                             self.mouse_controller.move_to(coords['x'], coords['y'])
                             if hasattr(self.mouse_controller, 'click'):
                                 self.mouse_controller.click()
                        else:
                             print(f"   (Mock) -> Mouse moved to X={coords['x']}, Y={coords['y']} and clicked.")

                    # Save structural topology
                    print("   [MEMORY ENGRAVE] Saving OS Tree Hash to Memory for instantaneous 0-latency recall.")
                    self.memory_bank.engrave(
                        app_context,
                        atomic_intent,
                        {"click_target": coords, "source": "dynamic_search", "path": ax_path},
                        tree_hash=current_tree_hash
                    )

                    final_msg = action_msg

                else:
                    print(f"   [FAILED] Action Agent returned: {action_msg}")
                    overall_success = False
                    final_msg = action_msg
                    break

        return overall_success, final_msg

import os
import sys
import logging

# Add root directory to sys.path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from agent_os.unified_core import UnifiedUICore
from agent_os.mouse_controller import SystemController
import tools.os_controller as os_ctrl
from orchestration.orchestrator import VisionClawOrchestrator
from orchestration.app_router import AppSelectionRouter
from orchestration.lightning_inference import LightningTaskInferencer
from orchestration.semantic_guard import SemanticGuardrail
from orchestration.action_agent import ActionSelectionAgent
from orchestration.memory_manager import ExecutionMemoryBank

logging.basicConfig(level=logging.INFO)

def test_instantiation():
    print("Testing Unified UI Core...")
    core = UnifiedUICore()
    print("OK")
    
    print("Testing Native Mouse Controller...")
    mouse = SystemController()
    print("OK")
    
    print("Testing MacOS Controller module access...")
    os_controller = os_ctrl
    print("OK")
    
    print("Testing Semantic Guardrail...")
    guard = SemanticGuardrail()
    print("OK")
    
    print("Testing Lightning Task Inferencer...")
    inferencer = LightningTaskInferencer()
    print("OK")
    
    print("Testing App Router...")
    router = AppSelectionRouter(os_ctrl)
    print("OK")
    
    print("Testing Action Selection Agent...")
    action_agent = ActionSelectionAgent(core, mouse)
    print("OK")
    
    print("Testing Memory Bank...")
    memory = ExecutionMemoryBank()
    print("OK")
    
    print("Testing Master Orchestrator...")
    orchestrator = VisionClawOrchestrator(core, os_ctrl, mouse)
    print("OK")
    
    print("\nALL COMPONENTS INSTANTIATED SUCCESSFULLY WITHOUT IMPORT OR RUNTIME CRASHES.")

if __name__ == "__main__":
    test_instantiation()

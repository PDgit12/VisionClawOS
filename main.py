import os
import sys
import logging
from colorama import Fore, Style, init

from agent_os.unified_core import UnifiedUICore
from agent_os.mouse_controller import SystemController
import tools.os_controller as os_ctrl
from orchestration.orchestrator import VisionClawOrchestrator

# Initialize colors
init(autoreset=True)

# Silence verbose logging from underlying libraries unless it's critical
logging.basicConfig(level=logging.WARNING)

def boot_visionclaw():
    print(Fore.CYAN + Style.BRIGHT + "\n\n===========================================")
    print(Fore.CYAN + "      VisionClaw OS: Terminal Link")
    print(Fore.CYAN + "===========================================\n")
    print(Fore.YELLOW + "[BOOT] 1. Initializing Unified UI Core (Kernel Hooks)...")
    unified_core = UnifiedUICore()
    
    print(Fore.YELLOW + "[BOOT] 2. Initializing Hardware Drivers...")
    mouse_controller = SystemController()
    os_controller = os_ctrl
    
    print(Fore.YELLOW + "[BOOT] 3. Initializing Cognitive Hierarchy (ZeroClaw+Google ADK)...")
    orchestrator = VisionClawOrchestrator(
        unified_core=unified_core, 
        os_controller=os_controller, 
        mouse_controller=mouse_controller
    )
    
    print(Fore.GREEN + Style.BRIGHT + "\n[SYSTEM ONLINE] VisionClaw Brain is active and listening.\n")
    
    while True:
        try:
            user_input = input(Fore.MAGENTA + Style.BRIGHT + "User Intent > " + Fore.WHITE)
            if user_input.lower() in ['exit', 'quit']:
                print(Fore.RED + "Shutting down VisionClaw...")
                break
                
            if not user_input.strip():
                continue
                
            # Fire the intent into the cognitive pipeline
            success, message = orchestrator.execute_intent(user_input)
            
            if success:
                print(Fore.GREEN + f"\n[SUCCESS] {message}\n")
            else:
                print(Fore.RED + f"\n[FAILED] {message}\n")
                
        except KeyboardInterrupt:
            print(Fore.RED + "\nShutting down VisionClaw...")
            break
        except Exception as e:
            print(Fore.RED + f"\n[UNEXPECTED KERNEL PANIC] {e}\n")

if __name__ == "__main__":
    boot_visionclaw()

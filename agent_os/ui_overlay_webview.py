import sys
import webview
import json

class OverlayAPI:
    def __init__(self, window):
        self.window = window
        self.approved = False

    def accept(self):
        self.approved = True
        self.window.destroy()

    def reject(self):
        self.approved = False
        self.window.destroy()

def launch_overlay(intent: str, x: int, y: int) -> bool:
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                margin: 0;
                padding: 0;
                width: 100vw;
                height: 100vh;
                background-color: rgba(30, 30, 30, 0.7);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                overflow: hidden;
            }}
            .target-crosshair {{
                position: absolute;
                left: {x}px;
                top: {y}px;
                width: 60px;
                height: 60px;
                transform: translate(-50%, -50%);
                border: 2px dashed #00ffd0;
                border-radius: 50%;
                pointer-events: none;
                animation: pulse 2s infinite;
            }}
            .target-dot {{
                position: absolute;
                left: {x}px;
                top: {y}px;
                width: 6px;
                height: 6px;
                background-color: #ff0055;
                border-radius: 50%;
                transform: translate(-50%, -50%);
                pointer-events: none;
            }}
            @keyframes pulse {{
                0% {{ box-shadow: 0 0 0 0 rgba(0, 255, 208, 0.4); }}
                70% {{ box-shadow: 0 0 0 20px rgba(0, 255, 208, 0); }}
                100% {{ box-shadow: 0 0 0 0 rgba(0, 255, 208, 0); }}
            }}
            .dialog-box {{
                position: absolute;
                bottom: 40px;
                left: 50%;
                transform: translateX(-50%);
                background: rgba(20, 20, 20, 0.85);
                backdrop-filter: blur(20px);
                -webkit-backdrop-filter: blur(20px);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 16px;
                padding: 24px 32px;
                color: white;
                text-align: center;
                box-shadow: 0 20px 40px rgba(0,0,0,0.5);
                min-width: 400px;
            }}
            h2 {{
                margin: 0 0 8px 0;
                font-size: 14px;
                text-transform: uppercase;
                letter-spacing: 1.5px;
                color: #00ffd0;
            }}
            p {{
                margin: 0 0 24px 0;
                font-size: 18px;
                font-weight: 300;
                line-height: 1.4;
            }}
            .btn-container {{
                display: flex;
                gap: 16px;
                justify-content: center;
            }}
            button {{
                padding: 12px 24px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
            }}
            .btn-allow {{
                background-color: #00ffd0;
                color: #000;
            }}
            .btn-allow:hover {{
                background-color: #00cca6;
                transform: translateY(-2px);
            }}
            .btn-deny {{
                background-color: rgba(255,255,255,0.1);
                color: white;
            }}
            .btn-deny:hover {{
                background-color: rgba(255,0,85,0.8);
                transform: translateY(-2px);
            }}
        </style>
    </head>
    <body>
        <div class="target-crosshair"></div>
        <div class="target-dot"></div>
        
        <div class="dialog-box">
            <h2>VisionClaw OS</h2>
            <p>Agent requests permission to execute:<br><strong>"{intent}"</strong></p>
            <div class="btn-container">
                <button class="btn-deny" onclick="pywebview.api.reject()">Abort Task</button>
                <button class="btn-allow" onclick="pywebview.api.accept()">Approve Action</button>
            </div>
        </div>
    </body>
    </html>
    """
    
    # We create a window placeholder, then bind the API to it
    window = webview.create_window(
        'VisionClaw UI Overlay',
        html=html_content,
        transparent=True,
        frameless=True,
        on_top=True,
        fullscreen=True
    )
    
    api = OverlayAPI(window)
    window.expose(api.accept, api.reject)
    
    # Pywebview blocks until the window is destroyed
    webview.start(gui='cocoa')
    
    return api.approved

if __name__ == '__main__':
    # Test script if run directly
    import sys
    intent = sys.argv[1] if len(sys.argv) > 1 else "Click 'Submit' Button"
    x = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    y = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    
    approved = launch_overlay(intent, x, y)
    print(json.dumps({"approved": approved}))

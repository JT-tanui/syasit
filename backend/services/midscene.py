"""
Midscene Integration - AI Visual Automation Service
https://github.com/web-infra-dev/midscene

Midscene.js is an AI-powered automation SDK that uses visual language models
to control web, Android, and iOS interfaces using natural language.
"""
import os
import json
import subprocess
import tempfile
import time
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class MidsceneService:
    """
    Integration service for Midscene.js visual automation.
    Allows the AI assistant to automate web/mobile UI tasks using natural language.
    """
    
    def __init__(self, working_dir: str = None):
        self.working_dir = working_dir or tempfile.mkdtemp(prefix="midscene_")
        self.node_path = self._find_node()
        self.is_installed = self._check_installation()
        
    def _find_node(self) -> Optional[str]:
        """Find Node.js executable"""
        for cmd in ["node", "node.exe", "/usr/local/bin/node"]:
            try:
                result = subprocess.run(
                    [cmd, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return cmd
            except:
                pass
        return None
    
    def _check_installation(self) -> bool:
        """Check if Midscene is installed"""
        package_json = Path(self.working_dir) / "package.json"
        if not package_json.exists():
            return False
        try:
            with open(package_json) as f:
                pkg = json.load(f)
                deps = pkg.get("dependencies", {})
                deps.update(pkg.get("devDependencies", {}))
                return "@midscene/web" in deps
        except:
            return False
    
    def install(self) -> Dict[str, Any]:
        """Install Midscene.js packages"""
        if not self.node_path:
            return {"success": False, "error": "Node.js not found"}
        
        try:
            # Initialize package.json if needed
            package_json = Path(self.working_dir) / "package.json"
            if not package_json.exists():
                subprocess.run(
                    ["npm", "init", "-y"],
                    cwd=self.working_dir,
                    capture_output=True,
                    timeout=30
                )
            
            # Install Midscene packages
            result = subprocess.run(
                ["npm", "install", "@midscene/web", "playwright"],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                self.is_installed = True
                return {"success": True, "message": "Midscene installed successfully"}
            else:
                return {"success": False, "error": result.stderr}
                
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Installation timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def generate_script(
        self,
        task: str,
        url: str = None,
        steps: List[str] = None,
        extract: Dict[str, str] = None
    ) -> str:
        """
        Generate a Midscene automation script from natural language.
        
        Args:
            task: Natural language description of what to do
            url: Starting URL (for web automation)
            steps: Optional list of step descriptions
            extract: Data to extract (key: description)
            
        Returns:
            Generated JavaScript code
        """
        script_lines = [
            "const { PlaywrightAgent } = require('@midscene/web');",
            "const { chromium } = require('playwright');",
            "",
            "(async () => {",
            "  const browser = await chromium.launch({ headless: false });",
            "  const page = await browser.newPage();",
            "  const agent = new PlaywrightAgent(page);",
            "",
        ]
        
        if url:
            script_lines.append(f'  await page.goto("{url}");')
            script_lines.append('  await page.waitForLoadState("networkidle");')
            script_lines.append("")
        
        # Add main task or steps
        if steps:
            for i, step in enumerate(steps):
                script_lines.append(f'  // Step {i+1}: {step}')
                script_lines.append(f'  await agent.aiAction("{step}");')
                script_lines.append("")
        else:
            script_lines.append(f'  // Task: {task}')
            script_lines.append(f'  await agent.aiAction("{task}");')
            script_lines.append("")
        
        # Add data extraction if requested
        if extract:
            script_lines.append("  // Extract data")
            script_lines.append("  const data = await agent.aiQuery({")
            for key, desc in extract.items():
                script_lines.append(f'    {key}: "{desc}",')
            script_lines.append("  });")
            script_lines.append("  console.log(JSON.stringify(data, null, 2));")
            script_lines.append("")
        
        script_lines.extend([
            "  await browser.close();",
            "})();",
        ])
        
        return "\n".join(script_lines)
    
    def run_script(
        self,
        script: str,
        timeout: int = 120
    ) -> Dict[str, Any]:
        """
        Execute a Midscene automation script.
        
        Args:
            script: JavaScript code to execute
            timeout: Maximum execution time in seconds
            
        Returns:
            Execution result with output and any extracted data
        """
        if not self.is_installed:
            install_result = self.install()
            if not install_result["success"]:
                return install_result
        
        # Write script to temp file
        script_path = Path(self.working_dir) / "automation.js"
        script_path.write_text(script)
        
        try:
            result = subprocess.run(
                [self.node_path, str(script_path)],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
                env={
                    **os.environ,
                    "MIDSCENE_MODEL_NAME": os.getenv("MIDSCENE_MODEL", "gemini-2.5-pro"),
                }
            )
            
            output = result.stdout
            
            # Try to parse JSON output (extracted data)
            try:
                data = json.loads(output)
                return {
                    "success": True,
                    "output": output,
                    "data": data,
                    "stderr": result.stderr
                }
            except json.JSONDecodeError:
                return {
                    "success": result.returncode == 0,
                    "output": output,
                    "stderr": result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Script timed out after {timeout}s"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def automate(
        self,
        task: str,
        url: str = None,
        steps: List[str] = None,
        extract: Dict[str, str] = None,
        timeout: int = 120
    ) -> Dict[str, Any]:
        """
        High-level API to automate a task using natural language.
        
        Args:
            task: What you want to accomplish
            url: URL to start from
            steps: Optional step-by-step instructions
            extract: Data fields to extract
            timeout: Max execution time
            
        Returns:
            Automation result
        """
        script = self.generate_script(task, url, steps, extract)
        return self.run_script(script, timeout)
    
    def web_search(self, query: str) -> Dict[str, Any]:
        """Search the web and extract results"""
        return self.automate(
            task=f'Search for "{query}" and extract the results',
            url="https://www.google.com",
            steps=[
                f'Type "{query}" in the search box',
                'Click the search button or press Enter',
                'Wait for results to load'
            ],
            extract={
                "results": "List of search result titles and descriptions",
                "urls": "List of result URLs"
            }
        )
    
    def scrape_page(self, url: str, fields: Dict[str, str]) -> Dict[str, Any]:
        """Scrape data from a webpage"""
        return self.automate(
            task=f"Extract data from the page",
            url=url,
            extract=fields
        )
    
    def fill_form(self, url: str, form_data: Dict[str, str]) -> Dict[str, Any]:
        """Fill and submit a form"""
        steps = []
        for field, value in form_data.items():
            steps.append(f'Fill "{value}" into the {field} field')
        steps.append("Submit the form")
        
        return self.automate(
            task="Fill and submit the form",
            url=url,
            steps=steps
        )


# Flask routes for Midscene
def create_midscene_routes(app):
    """Add Midscene routes to Flask app"""
    from flask import request, jsonify
    
    midscene = MidsceneService()
    
    @app.route('/api/midscene/automate', methods=['POST'])
    def midscene_automate():
        """Run a Midscene automation task"""
        data = request.json or {}
        
        result = midscene.automate(
            task=data.get("task", ""),
            url=data.get("url"),
            steps=data.get("steps"),
            extract=data.get("extract"),
            timeout=data.get("timeout", 120)
        )
        
        return jsonify(result)
    
    @app.route('/api/midscene/search', methods=['POST'])
    def midscene_search():
        """Web search using visual automation"""
        data = request.json or {}
        query = data.get("query", "")
        
        if not query:
            return jsonify({"error": "Query required"}), 400
        
        result = midscene.web_search(query)
        return jsonify(result)
    
    @app.route('/api/midscene/scrape', methods=['POST'])
    def midscene_scrape():
        """Scrape data from a URL"""
        data = request.json or {}
        url = data.get("url")
        fields = data.get("fields", {})
        
        if not url:
            return jsonify({"error": "URL required"}), 400
        
        result = midscene.scrape_page(url, fields)
        return jsonify(result)
    
    @app.route('/api/midscene/install', methods=['POST'])
    def midscene_install():
        """Install Midscene dependencies"""
        result = midscene.install()
        return jsonify(result)
    
    return app

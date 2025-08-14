from flask import Flask, jsonify, request
from flask_cors import CORS
import subprocess
import logging
import os
import json
from datetime import datetime
import threading
import time
import glob
from pathlib import Path
import socket
import psutil 
import signal

def load_config():
    """Load configuration from config.json if it exists, otherwise use defaults"""
    default_config = {
        "log_dir": "logs",
        "output_dir": "logs/output",
        "default_port": 8080,
        "script_timeout": 300,
        "max_concurrent_scripts": 10,
        "log_level": "INFO"
    }
    
    try:
        if os.path.exists("config.json"):
            with open("config.json") as f:
                config = json.load(f)
                return {**default_config, **config}
    except Exception as e:
        logging.warning(f"Failed to load config.json: {e}")
    
    return default_config

config = load_config()

# Ensure directories exist
os.makedirs(config["log_dir"], exist_ok=True)
os.makedirs(config["output_dir"], exist_ok=True)

# Configure logging
log_level = getattr(logging, config.get("log_level", "INFO").upper())
logging.basicConfig(
    level=log_level,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{config["log_dir"]}/rpa_api.log'),
        logging.StreamHandler()
    ]
)

app = Flask(__name__)
CORS(app)

def find_free_port(start_port=8080):
    """Find a free port starting from start_port"""
    port = start_port
    while port < start_port + 100:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', port))
                return port
        except OSError:
            port += 1
    return start_port

class RPAManager:
    def __init__(self):
        self.processes = {}  # Use script_name as consistent key
        self.scripts = self.discover_scripts()
        self.process_lock = threading.Lock()  # Thread safety
        
    def discover_scripts(self):
        """Automatically discover all Python RPA scripts in the directory"""
        scripts = {}
        python_files = glob.glob("*.py")
        python_files = [f for f in python_files if f not in ['rpa_api.py', 'rpa_api_fixed.py']]
        
        for script_file in python_files:
            script_name = Path(script_file).stem.lower()
            provider = self.extract_provider_name(script_name)
            
            scripts[script_name] = {
                'file': script_file,
                'provider': provider,
                'description': f'RPA automation script for {provider}',
                'endpoint': f'/run/{script_name}'
            }
            
        logging.info(f"Discovered {len(scripts)} RPA scripts")
        return scripts
    
    def extract_provider_name(self, filename):
        """Extract provider name from filename"""
        filename_lower = filename.lower()
        
        providers = {
            'anthem': 'Anthem',
            'aetna': 'Aetna', 
            'humana': 'Humana',
            'cigna': 'Cigna',
            'bcbs': 'Blue Cross Blue Shield',
            'bluecross': 'Blue Cross',
            'blueshield': 'Blue Shield',
            'kaiser': 'Kaiser Permanente',
            'unitedhealth': 'United Healthcare',
            'united': 'United Healthcare',
            'molina': 'Molina Healthcare',
            'centene': 'Centene',
            'wellcare': 'WellCare',
            'medicaid': 'Medicaid',
            'medicare': 'Medicare',
            'eligibility': 'Eligibility Check',
            'test': 'Test Script',
            'demo': 'Demo Script',
            'sample': 'Sample Script'
        }
        
        for key, value in providers.items():
            if key in filename_lower:
                return value
                
        return filename.replace('_', ' ').title()
    
    def start_script(self, script_name):
        """Start an RPA script with proper subprocess and threading"""
        with self.process_lock:
            if script_name not in self.scripts:
                return False, f"Script '{script_name}' not found"
                
            script_info = self.scripts[script_name]
            script_file = script_info['file']
            
            if not os.path.exists(script_file):
                return False, f"Script file '{script_file}' not found on disk"
            
            # Check if script is already running
            if script_name in self.processes:
                process_info = self.processes[script_name]
                if process_info.get('status') == 'running':
                    process = process_info.get('process')
                    if process and process.poll() is None:
                        return False, f"Script '{script_name}' is already running (PID: {process.pid})"
            
            # Check concurrent script limit
            running_count = len([p for p in self.processes.values() if p.get('status') == 'running'])
            if running_count >= config.get("max_concurrent_scripts", 10):
                return False, f"Maximum concurrent scripts limit reached ({running_count})"
            
            try:
                logging.info(f"Starting script: {script_name}")
                
                process = subprocess.Popen(
                    ['python', script_file],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    cwd=os.getcwd()
                )
                
                # Store with script_name as key for consistency
                self.processes[script_name] = {
                    'process': process,
                    'script_file': script_file,
                    'script_name': script_name,
                    'provider': script_info['provider'],
                    'start_time': datetime.now().isoformat(),
                    'status': 'running',
                    'pid': process.pid
                }
                
                # Start monitoring thread
                monitor_thread = threading.Thread(
                    target=self._monitor_process,
                    args=(script_name,),
                    name=f"Monitor-{script_name}",
                    daemon=True
                )
                monitor_thread.start()
                
                return True, f"{script_info['provider']} RPA launched successfully (PID: {process.pid})"
                
            except Exception as e:
                error_msg = f"Error starting {script_name}: {str(e)}"
                logging.error(error_msg)
                return False, error_msg
    
    def _monitor_process(self, script_name):
        """Monitor a running process in separate thread"""
        if script_name not in self.processes:
            return
            
        process_info = self.processes[script_name]
        process = process_info['process']
        
        try:
            stdout, stderr = process.communicate(timeout=config.get("script_timeout", 300))
            
            with self.process_lock:
                if script_name in self.processes:
                    process_info['status'] = 'completed' if process.returncode == 0 else 'failed'
                    process_info['end_time'] = datetime.now().isoformat()
                    process_info['return_code'] = process.returncode
                    process_info['stdout'] = stdout
                    process_info['stderr'] = stderr
            
            # Save output to log file
            log_name = f"{config['output_dir']}/{script_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            with open(log_name, "w") as f:
                f.write(f"Script: {script_name}\n")
                f.write(f"Start Time: {process_info['start_time']}\n")
                f.write(f"End Time: {process_info['end_time']}\n")
                f.write(f"Return Code: {process.returncode}\n")
                f.write("=" * 50 + "\n")
                f.write("STDOUT:\n")
                f.write(stdout)
                if stderr:
                    f.write("\n[STDERR]\n")
                    f.write(stderr)
            
            if process.returncode == 0:
                logging.info(f"Process {script_name} completed successfully")
            else:
                logging.warning(f"Process {script_name} failed with return code: {process.returncode}")
                
        except subprocess.TimeoutExpired:
            with self.process_lock:
                if script_name in self.processes:
                    self.processes[script_name]['status'] = 'timeout'
                    self.processes[script_name]['end_time'] = datetime.now().isoformat()
            logging.error(f"Process {script_name} timed out")
            
        except Exception as e:
            logging.error(f"Error monitoring process {script_name}: {str(e)}")
            with self.process_lock:
                if script_name in self.processes:
                    self.processes[script_name]['status'] = 'error'
                    self.processes[script_name]['error'] = str(e)
                    self.processes[script_name]['end_time'] = datetime.now().isoformat()
    
    def get_process_status(self, script_name):
        """Get status of a specific process"""
        with self.process_lock:
            if script_name not in self.processes:
                return None
            
            process_info = self.processes[script_name].copy()
            
            # Update status if process is still tracked as running
            if 'process' in process_info and process_info['status'] == 'running':
                process = self.processes[script_name]['process']
                if process.poll() is not None:
                    self.processes[script_name]['status'] = 'completed' if process.returncode == 0 else 'failed'
                    self.processes[script_name]['return_code'] = process.returncode
                    self.processes[script_name]['end_time'] = datetime.now().isoformat()
                    process_info = self.processes[script_name].copy()
            
            # Remove process object from returned info
            if 'process' in process_info:
                del process_info['process']
            
            return process_info
    
    def stop_process(self, script_name):
        """Stop a running process by script name"""
        with self.process_lock:
            if script_name not in self.processes:
                return False, f"Process '{script_name}' not found. Available processes: {list(self.processes.keys())}"
        
            process_info = self.processes[script_name]
            
            if 'process' not in process_info:
                return False, f"Process object not found for {script_name}"
            
            process = process_info['process']
            
            # Check if process is still running
            if process.poll() is not None:
                self.processes[script_name]['status'] = 'completed' if process.returncode == 0 else 'failed'
                return False, f"Process {script_name} is not running (already finished with code {process.returncode})"
        
        try:
            logging.info(f"Attempting to terminate process: {script_name} (PID: {process.pid})")
            
            # Try to get process tree using psutil
            try:
                parent = psutil.Process(process.pid)
                children = parent.children(recursive=True)
                
                # Terminate children first
                for child in children:
                    try:
                        logging.info(f"Terminating child process PID={child.pid}")
                        child.terminate()
                    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                        logging.warning(f"Could not terminate child PID={child.pid}: {e}")
                
                # Terminate parent
                parent.terminate()
                
                # Wait for processes to terminate
                gone, alive = psutil.wait_procs([parent] + children, timeout=5)
                
                # Force kill any remaining processes
                for p in alive:
                    try:
                        logging.warning(f"Force killing PID={p.pid}")
                        p.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                        
            except psutil.NoSuchProcess:
                # Process already terminated
                logging.info(f"Process {script_name} already terminated")
            except Exception as e:
                # Fallback to basic termination
                logging.warning(f"psutil failed, using basic termination: {e}")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            
            # Update process info
            with self.process_lock:
                if script_name in self.processes:
                    self.processes[script_name]['status'] = 'terminated'
                    self.processes[script_name]['end_time'] = datetime.now().isoformat()
                    self.processes[script_name]['return_code'] = process.returncode
            
            logging.info(f"Process {script_name} terminated successfully")
            return True, f"Process {script_name} terminated successfully"
            
        except Exception as e:
            error_msg = f"Error terminating {script_name}: {str(e)}"
            logging.error(error_msg)
            return False, error_msg
    
    def refresh_scripts(self):
        """Refresh the list of available scripts"""
        old_scripts = set(self.scripts.keys())
        self.scripts = self.discover_scripts()
        new_scripts = set(self.scripts.keys())
        
        added_scripts = new_scripts - old_scripts
        removed_scripts = old_scripts - new_scripts
        
        return len(old_scripts), len(new_scripts), list(added_scripts), list(removed_scripts)

# Initialize RPA Manager
rpa_manager = RPAManager()

@app.route('/', methods=['GET'])
def home():
    """API home with all discovered scripts"""
    return jsonify({
        "message": "RPA Automation API - Fixed Version",
        "version": "2.4.0",
        "total_scripts": len(rpa_manager.scripts),
        "discovered_scripts": {
            name: {
                "provider": info["provider"],
                "endpoint": info["endpoint"],
                "description": info["description"],
                "file": info["file"]
            }
            for name, info in rpa_manager.scripts.items()
        },
        "endpoints": {
            "run_script": "/run/<script_name> [POST]",
            "status_specific": "/status/<script_name> [GET]",
            "status_all": "/status [GET]",
            "stop_script": "/stop/<script_name> [POST]",
            "list_scripts": "/scripts [GET]",
            "refresh_scripts": "/refresh [POST]",
            "health_check": "/health [GET]",
            "logs": "/logs [GET]"
        },
        "timestamp": datetime.now().isoformat()
    })

@app.route('/scripts', methods=['GET'])
def list_scripts():
    """List all discovered RPA scripts"""
    active_threads = [t.name for t in threading.enumerate() if t.name.startswith("Monitor-")]
    
    return jsonify({
        "total_scripts": len(rpa_manager.scripts),
        "scripts": rpa_manager.scripts,
        "active_monitoring_threads": len(active_threads),
        "active_processes": list(rpa_manager.processes.keys()),
        "timestamp": datetime.now().isoformat()
    })

@app.route('/refresh', methods=['POST'])
def refresh_scripts():
    """Refresh the list of available scripts"""
    old_count, new_count, added_scripts, removed_scripts = rpa_manager.refresh_scripts()
    
    return jsonify({
        "message": "Scripts refreshed successfully",
        "old_count": old_count,
        "new_count": new_count,
        "added_scripts": added_scripts,
        "removed_scripts": removed_scripts,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/run/<script_name>', methods=['POST'])
def run_script_endpoint(script_name):
    """Universal endpoint to run any discovered RPA script"""
    success, message = rpa_manager.start_script(script_name)
    
    if success:
        script_info = rpa_manager.scripts[script_name]
        return jsonify({
            "status": "started",
            "message": message,
            "script_name": script_name,
            "provider": script_info['provider'],
            "script_file": script_info['file'],
            "timestamp": datetime.now().isoformat()
        })
    else:
        return jsonify({
            "status": "error",
            "message": message,
            "script_name": script_name,
            "available_scripts": list(rpa_manager.scripts.keys())
        }), 400 if "not found" in message else 409

@app.route("/status/<script_name>", methods=['GET'])
def get_status(script_name):
    """Get status of a specific script"""
    status_info = rpa_manager.get_process_status(script_name)
    
    if status_info is None:
        return jsonify({
            "script": script_name,
            "status": "not_found",
            "message": f"No process found for script '{script_name}'",
            "available_processes": list(rpa_manager.processes.keys()),
            "timestamp": datetime.now().isoformat()
        }), 404
    
    return jsonify({
        "script": script_name,
        "status_info": status_info,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/status', methods=['GET'])
def get_all_status():
    """Get status of all processes"""
    all_processes = {}
    running_count = 0
    completed_count = 0
    failed_count = 0
    
    for script_name in rpa_manager.processes:
        status = rpa_manager.get_process_status(script_name)
        if status:
            all_processes[script_name] = status
            if status['status'] == 'running':
                running_count += 1
            elif status['status'] == 'completed':
                completed_count += 1
            elif status['status'] in ['failed', 'error', 'timeout']:
                failed_count += 1
    
    return jsonify({
        "total_scripts_available": len(rpa_manager.scripts),
        "total_processes_tracked": len(all_processes),
        "running_processes": running_count,
        "completed_processes": completed_count,
        "failed_processes": failed_count,
        "processes": all_processes,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/stop/<script_name>', methods=['POST'])
def stop_script(script_name):
    """Stop a running script by name"""
    success, message = rpa_manager.stop_process(script_name)
    
    if success:
        return jsonify({
            "status": "stopped",
            "message": message,
            "script_name": script_name,
            "timestamp": datetime.now().isoformat()
        })
    else:
        return jsonify({
            "status": "error",
            "message": message,
            "script_name": script_name,
            "available_processes": list(rpa_manager.processes.keys())
        }), 400

@app.route('/logs', methods=['GET'])
def get_logs():
    """Get recent API logs"""
    try:
        log_file = f'{config["log_dir"]}/rpa_api.log'
        with open(log_file, 'r') as f:
            lines = f.readlines()
            recent_logs = lines[-100:] if len(lines) > 100 else lines
            return jsonify({
                "status": "success",
                "logs": [line.strip() for line in recent_logs],
                "total_lines": len(recent_logs),
                "log_file": log_file,
                "timestamp": datetime.now().isoformat()
            })
    except FileNotFoundError:
        return jsonify({
            "status": "info",
            "message": "No log file found",
            "logs": []
        })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    running_processes = len([p for p in rpa_manager.processes.values() if p.get('status') == 'running'])
    
    return jsonify({
        "status": "healthy",
        "scripts_discovered": len(rpa_manager.scripts),
        "active_processes": running_processes,
        "total_processes_tracked": len(rpa_manager.processes),
        "timestamp": datetime.now().isoformat()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "status": "error",
        "message": "Endpoint not found",
        "available_scripts": list(rpa_manager.scripts.keys())
    }), 404

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {str(error)}")
    return jsonify({
        "status": "error",
        "message": "Internal server error"
    }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', find_free_port(config["default_port"])))
    
    logging.info("Starting RPA API Server (Fixed Version)")
    logging.info(f"Discovered {len(rpa_manager.scripts)} scripts")
    logging.info(f"Server running on port {port}")
    
    try:
        app.run(debug=False, host='0.0.0.0', port=port, threaded=True)
    except Exception as e:
        logging.error(f"Server startup failed: {str(e)}")

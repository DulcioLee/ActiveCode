#!/usr/bin/env python3
import subprocess
import requests
import shutil

def run_nmap_scan(ip):
    """
    Runs an Nmap scan on the target IP to detect open port 80 and gather service version info.
    
    Args:
        ip (str): The target IP address.
    
    Returns:
        str: The output of the Nmap scan or an error message if nmap is not available.
    """
    # Check if nmap is installed
    if not shutil.which("nmap"):
        return "Error: Nmap is not installed or not in the system's PATH."

    # Prepare the Nmap command with version detection (-sV) for port 80 only (-p 80)
    command = ["nmap", "-sV", "-p", "80", ip]
    
    try:
        # Ensure user input is sanitized before using in subprocess
        sanitized_command = [arg for arg in command if isinstance(arg, str) and arg.isprintable()]
        # Run the command and capture the output.
        result = subprocess.run(sanitized_command, capture_output=True, text=True, timeout=30)
        output = result.stdout
        return output
    except subprocess.TimeoutExpired:
        return "Nmap scan timed out."
    except Exception as e:
        return f"Error running Nmap scan: {e}"

def http_banner_grab(ip):
    """
    Makes an HTTP GET request to the target IP on port 80 and returns headers and a snippet of content.
    
    Args:
        ip (str): The target IP address.
    
    Returns:
        dict: A dictionary containing HTTP headers and a content snippet.
    """
    url = f"http://{ip}"
    try:
        response = requests.get(url, timeout=10)
        headers = response.headers
        # Return the first 500 characters of the content for a brief look.
        content_snippet = response.text[:500]
        return {"headers": headers, "content_snippet": content_snippet}
    except requests.RequestException as e:
        return {"error": f"HTTP request failed: {e}"}

def main():
    target_ip = "192.168.0.117"
    
    print("=== Running Nmap Scan ===")
    nmap_output = run_nmap_scan(target_ip)
    print(nmap_output)
    
    print("\n=== HTTP Banner Grabbing ===")
    banner_info = http_banner_grab(target_ip)
    if "error" in banner_info:
        print(banner_info["error"])
    else:
        print("HTTP Headers:")
        for header, value in banner_info["headers"].items():
            print(f"  {header}: {value}")
        print("\nContent Snippet:")
        print(banner_info["content_snippet"])
    
if __name__ == "__main__":
    main()

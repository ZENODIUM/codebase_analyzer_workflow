#!/usr/bin/env python3
"""
Refactor Applier and Diff Generator

Extracts code changes from cluster analysis and applies them or shows diffs.
"""

import re
import os
import json
import difflib
from typing import Dict, List, Tuple, Optional
from pathlib import Path


def extract_code_changes(analysis_text: str) -> List[Dict]:
    """
    Extract code changes from analysis text.
    
    Returns list of changes with:
    - function_id
    - file_path
    - original_code
    - modified_code
    """
    changes = []
    
    # Pattern to match code change blocks
    # More flexible pattern to handle variations in formatting
    # Function: ...\nFile: ...\n\nOriginal Code:\n```python\n...\n```\n\nModified Code:\n```python\n...\n```
    pattern = r'Function:\s*(.+?)\n\s*File:\s*(.+?)\n\s*\n\s*Original Code:\s*```python\s*\n(.*?)```\s*\n\s*\n\s*Modified Code:\s*```python\s*\n(.*?)```'
    
    matches = re.finditer(pattern, analysis_text, re.DOTALL | re.MULTILINE | re.IGNORECASE)
    
    for match in matches:
        function_id = match.group(1).strip()
        file_path = match.group(2).strip()
        original_code = match.group(3).strip()
        modified_code = match.group(4).strip()
        
        changes.append({
            'function_id': function_id,
            'file_path': file_path,
            'original_code': original_code,
            'modified_code': modified_code
        })
    
    return changes


def generate_diff(original: str, modified: str, file_path: str, function_name: str) -> str:
    """Generate unified diff between original and modified code."""
    original_lines = original.splitlines(keepends=True)
    modified_lines = modified.splitlines(keepends=True)
    
    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile=f'{file_path} (original)',
        tofile=f'{file_path} (modified)',
        lineterm='',
        n=3
    )
    
    return ''.join(diff)


def apply_code_change(file_path: str, original_code: str, modified_code: str, codebase_path: str) -> Tuple[bool, str]:
    """
    Apply a code change to a file.
    
    Returns:
        (success: bool, message: str)
    """
    # Resolve file path
    full_path = None
    if os.path.isabs(file_path):
        full_path = file_path
    else:
        full_path = os.path.join(codebase_path, file_path)
        if not os.path.exists(full_path):
            normalized = file_path.replace("\\", "/")
            full_path = os.path.join(codebase_path, normalized)
        if not os.path.exists(full_path):
            filename = os.path.basename(file_path)
            for root, dirs, files in os.walk(codebase_path):
                if filename in files:
                    full_path = os.path.join(root, filename)
                    break
    
    if not full_path or not os.path.exists(full_path):
        return False, f"File not found: {file_path}"
    
    try:
        # Read current file
        with open(full_path, 'r', encoding='utf-8') as f:
            file_content = f.read()
        
        # Replace original code with modified code
        if original_code in file_content:
            new_content = file_content.replace(original_code, modified_code)
            
            # Write back
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            return True, f"Applied changes to {file_path}"
        else:
            # Try to find and replace (handle whitespace differences)
            original_normalized = '\n'.join(line.rstrip() for line in original_code.splitlines())
            file_lines = file_content.splitlines()
            
            # Find the function in the file
            found = False
            for i, line in enumerate(file_lines):
                if original_normalized.splitlines()[0].strip() in line:
                    # Try to match the function
                    potential_match = '\n'.join(file_lines[i:i+len(original_normalized.splitlines())])
                    if original_normalized.strip() in potential_match.replace(' ', '').replace('\t', ''):
                        # Replace
                        new_lines = file_lines[:i] + modified_code.splitlines() + file_lines[i+len(original_normalized.splitlines()):]
                        new_content = '\n'.join(new_lines)
                        
                        with open(full_path, 'w', encoding='utf-8') as f:
                            f.write(new_content)
                        
                        return True, f"Applied changes to {file_path}"
            
            return False, f"Could not find original code in {file_path}"
            
    except Exception as e:
        return False, f"Error applying changes: {str(e)}"


def save_code_changes(changes: List[Dict], output_dir: str) -> str:
    """Save code changes to a JSON file."""
    import json
    output_file = os.path.join(output_dir, "code_changes.json")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(changes, f, indent=2, ensure_ascii=False)
    
    return output_file


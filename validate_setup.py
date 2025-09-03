"""
Setup validation script for Budget Automation System
Checks if all dependencies and configurations are properly set up
"""

import sys
import os
import importlib
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor} is too old. Need Python 3.8+")
        return False


def check_required_packages():
    """Check if required Python packages are installed"""
    required_packages = [
        'fastapi', 'uvicorn', 'pydantic', 'python-dotenv',
        'google.auth', 'googleapiclient', 'PyPDF2', 'pdfplumber', 
        'spacy', 'sqlalchemy', 'loguru', 'requests', 'aiofiles'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            importlib.import_module(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - Not installed")
            missing_packages.append(package)
    
    return len(missing_packages) == 0, missing_packages


def check_spacy_models():
    """Check if spaCy language models are installed"""
    try:
        import spacy
        
        models_to_check = ['es_core_news_sm', 'en_core_web_sm']
        available_models = []
        
        for model in models_to_check:
            try:
                nlp = spacy.load(model)
                print(f"✅ spaCy model: {model}")
                available_models.append(model)
            except OSError:
                print(f"⚠️  spaCy model: {model} - Not installed")
        
        if available_models:
            print(f"✅ At least one spaCy model available")
            return True
        else:
            print("❌ No spaCy models available")
            return False
            
    except ImportError:
        print("❌ spaCy not installed")
        return False


def check_configuration_files():
    """Check if configuration files exist"""
    files_to_check = [
        ('.env', 'Environment configuration'),
        ('config/gmail_credentials.json', 'Gmail API credentials'),
        ('config/cost_rules.yaml', 'Cost calculation rules')
    ]
    
    all_exist = True
    
    for file_path, description in files_to_check:
        if os.path.exists(file_path):
            print(f"✅ {description}: {file_path}")
        else:
            print(f"⚠️  {description}: {file_path} - Missing")
            if file_path == '.env':
                print("   Copy from .env.example and configure")
            all_exist = False
    
    return all_exist


def check_directories():
    """Check if required directories exist"""
    directories = ['src', 'config', 'logs', 'temp', 'uploads']
    
    for directory in directories:
        if os.path.exists(directory):
            print(f"✅ Directory: {directory}")
        else:
            print(f"⚠️  Directory: {directory} - Missing, creating...")
            os.makedirs(directory, exist_ok=True)
    
    return True


def check_file_permissions():
    """Check if shell scripts are executable"""
    scripts = ['install.sh', 'run.sh']
    
    for script in scripts:
        if os.path.exists(script):
            if os.access(script, os.X_OK):
                print(f"✅ {script} is executable")
            else:
                print(f"⚠️  {script} is not executable")
                try:
                    os.chmod(script, 0o755)
                    print(f"   Fixed permissions for {script}")
                except Exception as e:
                    print(f"   Could not fix permissions: {e}")
        else:
            print(f"❌ {script} not found")
    
    return True


def main():
    """Main validation function"""
    print("🔍 Budget Automation System - Setup Validation")
    print("=" * 55)
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", lambda: check_required_packages()[0]),
        ("spaCy Models", check_spacy_models),
        ("Configuration Files", check_configuration_files),
        ("Directories", check_directories),
        ("File Permissions", check_file_permissions)
    ]
    
    all_passed = True
    
    for check_name, check_function in checks:
        print(f"\n📋 Checking {check_name}...")
        try:
            result = check_function()
            if not result:
                all_passed = False
        except Exception as e:
            print(f"❌ Error during {check_name} check: {e}")
            all_passed = False
    
    print(f"\n{'='*55}")
    
    if all_passed:
        print("🎉 All checks passed! System is ready to run.")
        print("\n🚀 Next steps:")
        print("   1. Configure your .env file")
        print("   2. Set up Gmail API credentials")
        print("   3. Run: ./run.sh")
        print("   4. Test with: python test_api.py")
    else:
        print("❌ Some checks failed. Please resolve issues above.")
        print("\n🔧 Common solutions:")
        print("   • Run: pip install -r requirements.txt")
        print("   • Run: python -m spacy download es_core_news_sm")
        print("   • Copy .env.example to .env and configure")
        print("   • Set up Gmail API credentials")
    
    print(f"\n📚 For detailed setup instructions, see README.md")


if __name__ == "__main__":
    main()
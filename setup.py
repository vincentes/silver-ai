#!/usr/bin/env python3
"""
Budget Automation System Setup Script
=====================================

This script provides easy setup options for different environments:
- Development setup
- Production deployment  
- Testing and validation
- Sample data processing
"""

import subprocess
import sys
import os
import shutil
from pathlib import Path


class BudgetSystemSetup:
    """Setup script for Budget Automation System"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.venv_path = self.project_root / "venv"
    
    def print_header(self):
        """Print setup header"""
        print("🏗️  Budget Automation System Setup")
        print("=" * 50)
        print()
    
    def check_python_version(self):
        """Check Python version compatibility"""
        if sys.version_info < (3, 8):
            print("❌ Error: Python 3.8 or higher is required")
            print(f"   Current version: {sys.version}")
            sys.exit(1)
        
        print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    def install_system_dependencies(self):
        """Install system-level dependencies"""
        print("📦 Installing system dependencies...")
        
        system_deps = [
            "curl", "wget", "git", "build-essential", 
            "default-jre"  # For tabula-py PDF processing
        ]
        
        try:
            # Check if we're on a Debian/Ubuntu system
            subprocess.run(["which", "apt-get"], check=True, capture_output=True)
            
            print("   Updating package lists...")
            subprocess.run(["sudo", "apt-get", "update"], check=True)
            
            print("   Installing dependencies...")
            subprocess.run(["sudo", "apt-get", "install", "-y"] + system_deps, check=True)
            
        except subprocess.CalledProcessError:
            print("   ⚠️  Could not install system dependencies automatically")
            print("   Please install manually: curl, wget, git, build-essential, default-jre")
        except FileNotFoundError:
            print("   ⚠️  Non-Debian system detected - please install dependencies manually")
    
    def create_virtual_environment(self):
        """Create Python virtual environment"""
        print("🐍 Setting up Python virtual environment...")
        
        if self.venv_path.exists():
            print("   Virtual environment already exists")
        else:
            subprocess.run([sys.executable, "-m", "venv", str(self.venv_path)], check=True)
            print("   ✅ Virtual environment created")
        
        return self.get_venv_python()
    
    def get_venv_python(self):
        """Get path to virtual environment Python"""
        if os.name == 'nt':  # Windows
            return str(self.venv_path / "Scripts" / "python.exe")
        else:  # Unix/Linux
            return str(self.venv_path / "bin" / "python")
    
    def install_python_dependencies(self):
        """Install Python package dependencies"""
        print("📚 Installing Python dependencies...")
        
        python_path = self.get_venv_python()
        
        # Upgrade pip first
        subprocess.run([python_path, "-m", "pip", "install", "--upgrade", "pip"], check=True)
        
        # Install requirements
        subprocess.run([python_path, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        
        print("   ✅ Python dependencies installed")
    
    def download_nlp_models(self):
        """Download SpaCy NLP models"""
        print("🧠 Downloading NLP models...")
        
        python_path = self.get_venv_python()
        
        models = ["es_core_news_sm", "en_core_web_sm"]
        
        for model in models:
            try:
                print(f"   Downloading {model}...")
                subprocess.run([python_path, "-m", "spacy", "download", model], check=True)
                print(f"   ✅ {model} installed")
            except subprocess.CalledProcessError:
                print(f"   ⚠️  Could not install {model} - will use fallback")
    
    def create_directories(self):
        """Create necessary directories"""
        print("📁 Creating directories...")
        
        directories = ["uploads", "processed", "logs"]
        
        for directory in directories:
            dir_path = self.project_root / directory
            dir_path.mkdir(exist_ok=True)
            print(f"   ✅ {directory}/")
    
    def setup_environment_file(self):
        """Setup environment configuration"""
        print("⚙️  Setting up environment configuration...")
        
        env_file = self.project_root / ".env"
        env_example = self.project_root / ".env.example"
        
        if not env_file.exists() and env_example.exists():
            shutil.copy(env_example, env_file)
            print("   ✅ .env file created from template")
            print("   ⚠️  Please edit .env with your email credentials!")
        else:
            print("   .env file already exists")
    
    def run_tests(self):
        """Run system tests"""
        print("🧪 Running system tests...")
        
        python_path = self.get_venv_python()
        
        try:
            subprocess.run([python_path, "test_system.py"], check=True)
            print("   ✅ All tests passed")
        except subprocess.CalledProcessError:
            print("   ⚠️  Some tests failed - check output above")
    
    def run_sample_demo(self):
        """Run sample data demo"""
        print("📊 Running sample data demo...")
        
        python_path = self.get_venv_python()
        
        try:
            subprocess.run([python_path, "main.py", "demo"], check=True)
            print("   ✅ Sample demo completed")
        except subprocess.CalledProcessError:
            print("   ⚠️  Demo failed - check output above")
    
    def development_setup(self):
        """Complete development environment setup"""
        self.print_header()
        self.check_python_version()
        
        print("🔧 Development Environment Setup")
        print("-" * 30)
        
        self.install_system_dependencies()
        self.create_virtual_environment()
        self.install_python_dependencies() 
        self.download_nlp_models()
        self.create_directories()
        self.setup_environment_file()
        
        print("\n🧪 Running validation tests...")
        self.run_tests()
        
        print("\n📊 Running sample demo...")
        self.run_sample_demo()
        
        print("\n🎉 Development setup complete!")
        print("\nNext steps:")
        print("1. Edit .env file with your email credentials")
        print("2. Adjust cost rules in .env as needed")
        print("3. Run: python main.py server")
        print("4. Visit: http://localhost:8000")
    
    def production_setup(self):
        """Production deployment setup"""
        self.print_header()
        
        print("🚀 Production Deployment Setup")
        print("-" * 30)
        
        # Check if Docker is available
        try:
            subprocess.run(["docker", "--version"], check=True, capture_output=True)
            print("✅ Docker detected")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ Docker not found. Please install Docker first.")
            print("   Run: curl -fsSL https://get.docker.com | sh")
            return False
        
        # Check if docker-compose is available
        try:
            subprocess.run(["docker-compose", "--version"], check=True, capture_output=True)
            print("✅ Docker Compose detected")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ Docker Compose not found. Installing...")
            try:
                subprocess.run([
                    "sudo", "curl", "-L", 
                    "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)",
                    "-o", "/usr/local/bin/docker-compose"
                ], check=True)
                subprocess.run(["sudo", "chmod", "+x", "/usr/local/bin/docker-compose"], check=True)
                print("✅ Docker Compose installed")
            except subprocess.CalledProcessError:
                print("❌ Could not install Docker Compose automatically")
                return False
        
        self.create_directories()
        self.setup_environment_file()
        
        print("\n🐳 Building Docker containers...")
        try:
            subprocess.run(["docker-compose", "build"], check=True)
            print("✅ Docker containers built successfully")
        except subprocess.CalledProcessError:
            print("❌ Docker build failed")
            return False
        
        print("\n🎉 Production setup complete!")
        print("\nNext steps:")
        print("1. Edit .env file with your email credentials and cost rules")
        print("2. Start system: docker-compose up -d")
        print("3. Check status: docker-compose ps")
        print("4. View logs: docker-compose logs -f")
        print("5. Access system: http://your-server-ip:8000")
        
        return True
    
    def quick_test(self):
        """Run quick validation test"""
        self.print_header()
        
        print("⚡ Quick System Test")
        print("-" * 20)
        
        # Check if virtual environment exists
        python_path = self.get_venv_python() if self.venv_path.exists() else sys.executable
        
        try:
            # Test basic imports
            subprocess.run([python_path, "-c", "import models, email_analyzer, pdf_extractor, cost_calculator"], check=True)
            print("✅ Core modules import successfully")
            
            # Test sample data processing
            subprocess.run([python_path, "-c", """
from pdf_extractor import PDFExtractor
from cost_calculator import CostCalculator

extractor = PDFExtractor()
calculator = CostCalculator()

project_info = extractor.extract_sample_data()
project_estimate = calculator.calculate_project_estimate(project_info)

print(f'Sample data: {len(project_info.openings)} openings')
print(f'Total cost: ${project_estimate.total_project_cost:.2f}')
"""], check=True)
            
            print("✅ Sample data processing works")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Test failed: {e}")
            return False
        
        print("\n🎉 System test passed!")
        return True


def main():
    """Main setup script entry point"""
    setup = BudgetSystemSetup()
    
    if len(sys.argv) < 2:
        print("Budget Automation System Setup")
        print("Usage:")
        print("  python setup.py dev          # Development setup")
        print("  python setup.py prod         # Production setup")
        print("  python setup.py test         # Quick test")
        print("  python setup.py demo         # Run demo only")
        return
    
    command = sys.argv[1].lower()
    
    if command == "dev":
        setup.development_setup()
    elif command == "prod":
        setup.production_setup()
    elif command == "test":
        setup.quick_test()
    elif command == "demo":
        setup.print_header()
        setup.check_python_version()
        setup.run_sample_demo()
    else:
        print(f"❌ Unknown command: {command}")


if __name__ == "__main__":
    main()
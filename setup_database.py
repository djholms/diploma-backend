"""Complete database initialization and seeding script
   
This script will:
1. Initialize database (create tables, roles, admin user)
2. Load all test data (users, menu, orders)
3. Exit with code 0 on success, 1 on failure
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.init_system import init_system
from src.data.database import engine


# Import seed_database main function
async def seed_data():
    """Import and run seed_database main function"""
    from src.fake.seed_database import main as seed_main
    return await seed_main()


async def main():
    """Main function - initialize and seed database"""
    print("\n" + "="*70)
    print("COMPLETE DATABASE INITIALIZATION AND SEEDING")
    print("="*70 + "\n")
    
    try:
        # Step 1: Initialize system (tables, roles, admin)
        print("STEP 1: Initializing system...")
        print("-"*70)
        success = await init_system()
        if not success:
            print("\n✗ System initialization failed")
            return 1
        print("-"*70)
        print("✓ System initialization complete\n")
        
        # Step 2: Seed database with test data
        print("STEP 2: Seeding database with test data...")
        print("-"*70)
        seed_result = await seed_data()
        if seed_result != 0:
            print("\n✗ Database seeding failed")
            return 1
        print("-"*70)
        
        print("\n" + "="*70)
        print("✓✓✓ COMPLETE DATABASE SETUP FINISHED SUCCESSFULLY ✓✓✓")
        print("="*70)
        print("\nYou can now:")
        print("  1. Start the server: cd src && python main.py")
        print("  2. Access API docs: http://localhost:8000/docs")
        print("  3. Login with admin/admin123 or any test user")
        print("\nTest users:")
        print("  - admin/admin123 (admin)")
        print("  - manager1/manager123 (manager)")
        print("  - cashier1/cashier123 (cashier)")
        print("  - cook1/cook123 (cook)")
        print("  - waiter1/waiter123 (waiter)")
        print("\n" + "="*70 + "\n")
        
        return 0
        
    except Exception as e:
        print("\n" + "="*70)
        print("✗✗✗ DATABASE SETUP FAILED ✗✗✗")
        print("="*70)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        print("\n" + "="*70 + "\n")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
    finally:
        # Ensure engine is properly disposed to release all connections
        asyncio.run(engine.dispose())
    sys.exit(exit_code)

"""Load fake menu data into database"""
import asyncio
import sys
from pathlib import Path
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.data.database import async_session_maker
from src.data.models.menu import Category, MenuItem
from src.fake.menu_data import CATEGORIES_DATA, MENU_ITEMS_DATA
from sqlalchemy import select


async def load_menu_data():
    """Load fake menu data into database"""
    print("\n" + "="*60)
    print("LOADING FAKE MENU DATA")
    print("="*60 + "\n")
    
    async with async_session_maker() as session:
        # Load categories
        print("Loading categories...")
        category_map = {}
        
        for cat_data in CATEGORIES_DATA:
            # Check if exists
            result = await session.execute(
                select(Category).where(Category.name == cat_data["name"])
            )
            category = result.scalar_one_or_none()
            
            if not category:
                category = Category(**cat_data)
                session.add(category)
                await session.flush()
                print(f"  ✓ Created: {category.name}")
            else:
                print(f"  - Exists: {category.name}")
            
            category_map[cat_data["name"]] = category
        
        await session.commit()
        print(f"\n✓ Categories loaded: {len(category_map)}\n")
        
        # Load menu items
        print("Loading menu items...")
        items_created = 0
        items_existed = 0
        
        for item_data in MENU_ITEMS_DATA:
            category_name = item_data.pop("category_name")
            category = category_map[category_name]
            
            # Check if exists
            result = await session.execute(
                select(MenuItem).where(
                    MenuItem.name == item_data["name"],
                    MenuItem.category_id == category.id
                )
            )
            menu_item = result.scalar_one_or_none()
            
            if not menu_item:
                # Convert price to Decimal
                item_data_copy = item_data.copy()
                item_data_copy["price"] = Decimal(item_data_copy["price"])
                item_data_copy["category_id"] = category.id
                
                menu_item = MenuItem(**item_data_copy)
                session.add(menu_item)
                items_created += 1
                print(f"  ✓ Created: {menu_item.name} ({category_name})")
            else:
                items_existed += 1
                print(f"  - Exists: {item_data['name']} ({category_name})")
        
        await session.commit()
        print(f"\n✓ Menu items loaded:")
        print(f"  - Created: {items_created}")
        print(f"  - Existed: {items_existed}")
        print(f"  - Total: {items_created + items_existed}\n")
    
    print("="*60)
    print("✓ FAKE MENU DATA LOADED SUCCESSFULLY")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(load_menu_data())

"""Complete database seeding script - loads all test data"""
import asyncio
import sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timedelta
import random

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import select
from src.data.database import async_session_maker
from src.data.models.user import User, Role
from src.data.models.menu import Category, MenuItem
from src.data.models.order import Order, OrderItem, Payment, OrderStatus, PaymentMethod, PaymentStatus
from src.data.models.employee import Employee
from src.data.models.corporate_order import (
    CorporateOrder, CorporateOrderItem, MealDistribution, CorporateOrderStatus
)
from src.service.security import get_password_hash
from src.fake.menu_data import CATEGORIES_DATA, MENU_ITEMS_DATA


async def seed_users(session):
    """Create test users with different roles"""
    print("Loading users...")
    
    # Get all roles
    result = await session.execute(select(Role))
    roles_dict = {role.name: role for role in result.scalars().all()}
    
    users_data = [
        {
            "username": "manager1",
            "email": "manager1@spasinnya.local",
            "password": "manager123",
            "full_name": "Олександр Менеджеров",
            "roles": ["manager"]
        },
        {
            "username": "cashier1",
            "email": "cashier1@spasinnya.local",
            "password": "cashier123",
            "full_name": "Марія Касирова",
            "roles": ["cashier"]
        },
        {
            "username": "cashier2",
            "email": "cashier2@spasinnya.local",
            "password": "cashier123",
            "full_name": "Іван Касиренко",
            "roles": ["cashier"]
        },
        {
            "username": "cook1",
            "email": "cook1@spasinnya.local",
            "password": "cook123",
            "full_name": "Петро Кухарчук",
            "roles": ["cook"]
        },
        {
            "username": "cook2",
            "email": "cook2@spasinnya.local",
            "password": "cook123",
            "full_name": "Ольга Поварова",
            "roles": ["cook"]
        },
        {
            "username": "waiter1",
            "email": "waiter1@spasinnya.local",
            "password": "waiter123",
            "full_name": "Анна Офіціантова",
            "roles": ["waiter"]
        },
        {
            "username": "waiter2",
            "email": "waiter2@spasinnya.local",
            "password": "waiter123",
            "full_name": "Дмитро Серверов",
            "roles": ["waiter"]
        },
    ]
    
    created_users = []
    for user_data in users_data:
        # Check if exists
        result = await session.execute(
            select(User).where(User.username == user_data["username"])
        )
        user = result.scalar_one_or_none()
        
        if not user:
            role_names = user_data.pop("roles")
            password = user_data.pop("password")
            
            user = User(
                **user_data,
                hashed_password=get_password_hash(password),
                is_active=True,
                is_superuser=False,
                roles=[roles_dict[role_name] for role_name in role_names]
            )
            session.add(user)
            await session.flush()
            created_users.append(user)
            print(f"  ✓ Created: {user.username} ({', '.join(role_names)})")
        else:
            created_users.append(user)
            print(f"  - Exists: {user_data['username']}")
    
    await session.commit()
    print(f"✓ Users loaded: {len(created_users)}\n")
    return created_users


async def seed_menu(session):
    """Load menu categories and items"""
    print("Loading menu...")
    
    # Load categories
    category_map = {}
    for cat_data in CATEGORIES_DATA:
        result = await session.execute(
            select(Category).where(Category.name == cat_data["name"])
        )
        category = result.scalar_one_or_none()
        
        if not category:
            category = Category(**cat_data)
            session.add(category)
            await session.flush()
            print(f"  ✓ Category: {category.name}")
        else:
            print(f"  - Category exists: {cat_data['name']}")
        
        category_map[cat_data["name"]] = category
    
    await session.commit()
    
    # Load menu items
    menu_items = []
    for item_data in MENU_ITEMS_DATA:
        category_name = item_data.pop("category_name")
        category = category_map[category_name]
        
        result = await session.execute(
            select(MenuItem).where(
                MenuItem.name == item_data["name"],
                MenuItem.category_id == category.id
            )
        )
        menu_item = result.scalar_one_or_none()
        
        if not menu_item:
            item_data_copy = item_data.copy()
            item_data_copy["price"] = Decimal(item_data_copy["price"])
            item_data_copy["category_id"] = category.id
            
            menu_item = MenuItem(**item_data_copy)
            session.add(menu_item)
            await session.flush()
            menu_items.append(menu_item)
            print(f"  ✓ Item: {menu_item.name}")
        else:
            menu_items.append(menu_item)
            print(f"  - Item exists: {item_data['name']}")
    
    await session.commit()
    print(f"✓ Menu loaded: {len(category_map)} categories, {len(menu_items)} items\n")
    return menu_items


async def seed_orders(session, users, menu_items):
    """Create test orders with items and payments"""
    print("Loading orders...")
    
    # Get cashiers - reload with eager loading of roles
    result = await session.execute(
        select(User).where(User.id.in_([u.id for u in users]))
    )
    users_with_roles = result.scalars().all()
    
    cashiers = []
    for u in users_with_roles:
        # Load roles if not already loaded
        await session.refresh(u, ['roles'])
        if any(r.name == "cashier" for r in u.roles):
            cashiers.append(u)
    
    if not cashiers:
        print("  ! No cashiers found, using first user")
        cashiers = users_with_roles[:1]
    
    # Check if orders exist
    result = await session.execute(select(Order))
    existing_orders = result.scalars().all()
    
    if existing_orders:
        print(f"  - Orders already exist: {len(existing_orders)}")
        return existing_orders
    
    # Create orders
    orders_to_create = [
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 3,
            "discount": Decimal("0"),
            "payment_method": PaymentMethod.CASH,
            "days_ago": 5
        },
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 2,
            "discount": Decimal("10.00"),
            "discount_reason": "Акція",
            "payment_method": PaymentMethod.CARD,
            "days_ago": 5
        },
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 4,
            "discount": Decimal("0"),
            "payment_method": PaymentMethod.CASH,
            "days_ago": 4
        },
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 1,
            "discount": Decimal("0"),
            "payment_method": PaymentMethod.CARD,
            "days_ago": 3
        },
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 5,
            "discount": Decimal("20.00"),
            "discount_reason": "Знижка постійному клієнту",
            "payment_method": PaymentMethod.CASH,
            "days_ago": 2
        },
        {
            "status": OrderStatus.COMPLETED,
            "items_count": 2,
            "discount": Decimal("0"),
            "payment_method": PaymentMethod.CARD,
            "days_ago": 1
        },
        {
            "status": OrderStatus.READY,
            "items_count": 3,
            "discount": Decimal("0"),
            "payment_method": PaymentMethod.CASH,
            "days_ago": 0
        },
        {
            "status": OrderStatus.PREPARING,
            "items_count": 2,
            "discount": Decimal("5.00"),
            "discount_reason": "Помилка касира",
            "payment_method": PaymentMethod.CARD,
            "days_ago": 0
        },
        {
            "status": OrderStatus.CONFIRMED,
            "items_count": 4,
            "discount": Decimal("0"),
            "payment_method": None,
            "days_ago": 0
        },
        {
            "status": OrderStatus.PENDING,
            "items_count": 1,
            "discount": Decimal("0"),
            "payment_method": None,
            "days_ago": 0
        },
    ]
    
    created_orders = []
    order_number = 1000
    
    for order_data in orders_to_create:
        order_number += 1
        cashier = random.choice(cashiers)
        items_count = order_data.pop("items_count")
        payment_method = order_data.pop("payment_method")
        days_ago = order_data.pop("days_ago")
        
        # Calculate created_at
        created_at = datetime.utcnow() - timedelta(days=days_ago, hours=random.randint(0, 23), minutes=random.randint(0, 59))
        
        # Select random menu items
        selected_items = random.sample(menu_items, min(items_count, len(menu_items)))
        
        # Calculate subtotal
        subtotal = sum(item.price * random.randint(1, 3) for item in selected_items)
        discount = order_data.get("discount", Decimal("0"))
        total = subtotal - discount
        
        # Create order
        order = Order(
            order_number=f"ORD-{order_number}",
            cashier_id=cashier.id,
            status=order_data["status"],
            subtotal=subtotal,
            discount_amount=discount,
            discount_reason=order_data.get("discount_reason"),
            total_amount=total,
            created_at=created_at,
            updated_at=created_at,
            completed_at=created_at if order_data["status"] == OrderStatus.COMPLETED else None
        )
        session.add(order)
        await session.flush()
        
        # Create order items
        for menu_item in selected_items:
            quantity = random.randint(1, 3)
            order_item = OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                item_name=menu_item.name,
                item_price=menu_item.price,
                quantity=quantity,
                subtotal=menu_item.price * quantity,
                notes=random.choice([None, "Без цибулі", "Добре прожарити", "Менше солі", None, None])
            )
            session.add(order_item)
        
        # Create payment if order is ready or completed
        if payment_method and order.status in [OrderStatus.READY, OrderStatus.COMPLETED]:
            payment_status = PaymentStatus.COMPLETED if order.status == OrderStatus.COMPLETED else PaymentStatus.PENDING
            
            amount_received = None
            if payment_method == PaymentMethod.CASH:
                amount_received = total + Decimal(random.choice([0, 10, 20, 50]))
            
            change = Decimal("0")
            if payment_method == PaymentMethod.CASH and amount_received:
                change = amount_received - total
            
            payment = Payment(
                order_id=order.id,
                payment_method=payment_method,
                payment_status=payment_status,
                amount=total,
                amount_received=amount_received,
                change_amount=change,
                receipt_number=f"RCP-{order_number}" if payment_status == PaymentStatus.COMPLETED else None,
                completed_at=created_at if payment_status == PaymentStatus.COMPLETED else None
            )
            
            session.add(payment)
        
        created_orders.append(order)
        print(f"  ✓ Order: {order.order_number} - {order.status.value} - {total} UAH")
    
    await session.commit()
    print(f"✓ Orders loaded: {len(created_orders)}\n")
    return created_orders


async def seed_employees(session):
    """Create test employees for corporate meal management"""
    print("Loading employees...")
    
    employees_data = [
        {
            "personnel_number": "EMP-001",
            "full_name": "Іванов Іван Іванович",
            "position": "Менеджер",
            "pin_code": "1234"
        },
        {
            "personnel_number": "EMP-002",
            "full_name": "Петренко Петро Петрович",
            "position": "Інженер",
            "pin_code": "2345"
        },
        {
            "personnel_number": "EMP-003",
            "full_name": "Сидоренко Сидір Сидорович",
            "position": "Бухгалтер",
            "pin_code": "3456"
        },
        {
            "personnel_number": "EMP-004",
            "full_name": "Коваленко Ольга Миколаївна",
            "position": "Секретар",
            "pin_code": "4567"
        },
        {
            "personnel_number": "EMP-005",
            "full_name": "Шевченко Тарас Григорович",
            "position": "Програміст",
            "pin_code": "5678"
        },
        {
            "personnel_number": "EMP-006",
            "full_name": "Мельник Марія Олександрівна",
            "position": "Дизайнер",
            "pin_code": None
        },
        {
            "personnel_number": "EMP-007",
            "full_name": "Бондаренко Андрій Васильович",
            "position": "Водій",
            "pin_code": None
        },
    ]
    
    created_employees = []
    for emp_data in employees_data:
        # Check if exists
        result = await session.execute(
            select(Employee).where(Employee.personnel_number == emp_data["personnel_number"])
        )
        employee = result.scalar_one_or_none()
        
        if not employee:
            pin_code = emp_data.pop("pin_code", None)
            employee = Employee(
                **emp_data,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            # Hash PIN if provided - use same method as user passwords
            if pin_code:
                from src.service.security import get_password_hash
                employee.pin_code = get_password_hash(pin_code)
            
            session.add(employee)
            await session.flush()
            
            # Generate QR code
            import uuid
            employee.qr_code = f"EMP-{employee.id}-{employee.personnel_number}-{uuid.uuid4().hex[:8]}"
            
            created_employees.append(employee)
            print(f"  ✓ Employee: {employee.personnel_number} - {employee.full_name}")
    
    await session.commit()
    print(f"✓ Employees loaded: {len(created_employees)}\n")
    return created_employees


async def seed_corporate_orders(session, users, menu_items, employees):
    """Create test corporate orders and distributions"""
    print("Loading corporate orders...")
    
    # Get manager user for created_by
    manager = next((u for u in users if "manager" in [r.name for r in u.roles]), users[0])
    
    # Create orders for next 7 days
    created_orders = []
    base_date = datetime.now().date() + timedelta(days=1)
    
    for day_offset in range(5):  # Mon-Fri
        order_date = base_date + timedelta(days=day_offset)
        
        # Create order
        import uuid
        date_str = order_date.strftime("%Y%m%d")
        order_number = f"CORP-{date_str}-{uuid.uuid4().hex[:6].upper()}"
        
        order = CorporateOrder(
            order_number=order_number,
            order_date=order_date,
            organization_name="ТОВ «Технопарк»",
            contact_person="Іванова Наталія",
            contact_phone="+380501234567",
            status=CorporateOrderStatus.CONFIRMED if day_offset == 0 else CorporateOrderStatus.DRAFT,
            created_by_id=manager.id,
            notes=f"Замовлення на {order_date.strftime('%A, %d.%m.%Y')}",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        if day_offset == 0:
            order.confirmed_at = datetime.utcnow()
        
        # Add items (Borsch + Main dish + Side + Beverage for 7 people)
        total_portions = 0
        total_amount = Decimal("0.00")
        
        # Select items for the order
        selected_items = [
            (4, 7),   # Borsch - 7 portions
            (9, 7),   # Main dish - 7 portions
            (14, 7),  # Side - 7 portions
            (22, 7),  # Beverage - 7 portions
        ]
        
        for menu_item_id, quantity in selected_items:
            menu_item = next((mi for mi in menu_items if mi.id == menu_item_id), None)
            if menu_item:
                subtotal = menu_item.price * quantity
                
                order_item = CorporateOrderItem(
                    menu_item_id=menu_item.id,
                    item_name=menu_item.name,
                    item_price=menu_item.price,
                    quantity=quantity,
                    subtotal=subtotal,
                    created_at=datetime.utcnow()
                )
                order.items.append(order_item)
                
                total_portions += quantity
                total_amount += subtotal
        
        order.total_portions = total_portions
        order.total_amount = total_amount
        
        session.add(order)
        await session.flush()
        
        # If order is confirmed (first day), add some distributions
        if day_offset == 0 and employees:
            # Distribute to first 3 employees
            cashier = next((u for u in users if "cashier" in [r.name for r in u.roles]), manager)
            
            for i, employee in enumerate(employees[:3]):
                distribution = MealDistribution(
                    corporate_order_id=order.id,
                    employee_id=employee.id,
                    distributed_at=datetime.utcnow() - timedelta(hours=1, minutes=i*5),
                    distributed_by_id=cashier.id,
                    verification_method="QR" if i % 2 == 0 else "PIN",
                    is_cancelled=False
                )
                session.add(distribution)
        
        created_orders.append(order)
        print(f"  ✓ Corporate Order: {order.order_number} - {order.status.value} - {order.total_amount} UAH")
    
    await session.commit()
    print(f"✓ Corporate orders loaded: {len(created_orders)}\n")
    return created_orders


async def main():
    """Main seeding function"""
    print("\n" + "="*60)
    print("SEEDING DATABASE WITH ALL TEST DATA")
    print("="*60 + "\n")
    
    try:
        async with async_session_maker() as session:
            # 1. Load users (roles should already exist from init_system)
            users = await seed_users(session)
            
            # 2. Load menu data
            menu_items = await seed_menu(session)
            
            # 3. Create orders with items and payments
            orders = await seed_orders(session, users, menu_items)
            
            # 4. Load employees for corporate meal management
            employees = await seed_employees(session)
            
            # 5. Create corporate orders and meal distributions
            corporate_orders = await seed_corporate_orders(session, users, menu_items, employees)
        
        print("="*60)
        print("✓ DATABASE SEEDING COMPLETE")
        print("="*60)
        print(f"\nSummary:")
        print(f"  - Users: {len(users)}")
        print(f"  - Menu items: {len(menu_items)}")
        print(f"  - Orders: {len(orders)}")
        print(f"  - Employees: {len(employees)}")
        print(f"  - Corporate orders: {len(corporate_orders)}")
        print("\n" + "="*60 + "\n")
        
        return 0
        
    except Exception as e:
        print("\n" + "="*60)
        print("✗ DATABASE SEEDING FAILED")
        print("="*60)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        print("\n" + "="*60 + "\n")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

"""Fake menu data for testing"""

CATEGORIES_DATA = [
    {
        "name": "Салати",
        "description": "Свіжі салати з сезонних овочів",
        "display_order": 1,
        "is_active": True
    },
    {
        "name": "Перші страви",
        "description": "Гарячі супи та борщі",
        "display_order": 2,
        "is_active": True
    },
    {
        "name": "Другі страви",
        "description": "М'ясні та рибні страви з гарніром",
        "display_order": 3,
        "is_active": True
    },
    {
        "name": "Гарніри",
        "description": "Картопля, каші, овочі",
        "display_order": 4,
        "is_active": True
    },
    {
        "name": "Десерти",
        "description": "Солодощі та випічка",
        "display_order": 5,
        "is_active": True
    },
    {
        "name": "Напої",
        "description": "Гарячі та холодні напої",
        "display_order": 6,
        "is_active": True
    },
]

MENU_ITEMS_DATA = [
    # Салати (category_id будe 1)
    {
        "category_name": "Салати",
        "name": "Салат Грецький",
        "description": "Огірки, помідори, оливки, фета, оливкова олія",
        "price": "85.00",
        "image_url": "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "is_featured": True,
        "preparation_time": 10,
        "calories": 180
    },
    {
        "category_name": "Салати",
        "name": "Цезар з куркою",
        "description": "Салат ромен, курка, пармезан, соус цезар, грінки",
        "price": "95.00",
        "image_url": "https://images.unsplash.com/photo-1546793665-c74683f339c1?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "is_featured": True,
        "preparation_time": 12,
        "calories": 320
    },
    {
        "category_name": "Салати",
        "name": "Вітамінний",
        "description": "Капуста, морква, зелень, олія",
        "price": "45.00",
        "image_url": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 8,
        "calories": 90
    },
    
    # Перші страви (category_id будe 2)
    {
        "category_name": "Перші страви",
        "name": "Борщ український",
        "description": "Класичний борщ зі сметаною та пампушками",
        "price": "65.00",
        "image_url": "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "is_featured": True,
        "preparation_time": 15,
        "calories": 250
    },
    {
        "category_name": "Перші страви",
        "name": "Солянка збірна",
        "description": "М'ясна солянка з ковбасками, оливками, лимоном",
        "price": "75.00",
        "image_url": "https://images.unsplash.com/photo-1547592166-23ac45744acd?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "preparation_time": 15,
        "calories": 320
    },
    {
        "category_name": "Перші страви",
        "name": "Суп курячий з локшиною",
        "description": "Домашній курячий бульйон з локшиною",
        "price": "55.00",
        "image_url": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 12,
        "calories": 180
    },
    {
        "category_name": "Перші страви",
        "name": "Крем-суп грибний",
        "description": "Вершковий суп з лісовими грибами",
        "price": "70.00",
        "image_url": "https://images.unsplash.com/photo-1547592180-85f173990554?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 4,
        "preparation_time": 12,
        "calories": 220
    },
    
    # Другі страви (category_id будe 3)
    {
        "category_name": "Другі страви",
        "name": "Котлета по-київськи",
        "description": "Куряча котлета з вершковим маслом та зеленню",
        "price": "120.00",
        "image_url": "https://images.unsplash.com/photo-1632778149955-e80f8ceca2e8?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "is_featured": True,
        "preparation_time": 25,
        "calories": 480
    },
    {
        "category_name": "Другі страви",
        "name": "Біфштекс з яйцем",
        "description": "Соковитий біфштекс з яєчнею",
        "price": "145.00",
        "image_url": "https://images.unsplash.com/photo-1544025162-d76694265947?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "is_featured": True,
        "preparation_time": 20,
        "calories": 520
    },
    {
        "category_name": "Другі страви",
        "name": "Голубці",
        "description": "Капустяні голубці з м'ясом та рисом у томатному соусі",
        "price": "85.00",
        "image_url": "https://images.unsplash.com/photo-1574484284002-952d92456975?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 18,
        "calories": 350
    },
    {
        "category_name": "Другі страви",
        "name": "Риба запечена",
        "description": "Філе судака з овочами в духовці",
        "price": "130.00",
        "image_url": "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 4,
        "preparation_time": 30,
        "calories": 280
    },
    {
        "category_name": "Другі страви",
        "name": "Деруни зі сметаною",
        "description": "Картопляні деруни подаються зі сметаною",
        "price": "70.00",
        "image_url": "https://images.unsplash.com/photo-1625937286074-9ca519d5d9df?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 5,
        "preparation_time": 15,
        "calories": 320
    },
    
    # Гарніри (category_id будe 4)
    {
        "category_name": "Гарніри",
        "name": "Картопляне пюре",
        "description": "Ніжне пюре з вершковим маслом",
        "price": "35.00",
        "image_url": "https://images.unsplash.com/photo-1529692236671-f1f6cf9683ba?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "preparation_time": 10,
        "calories": 180
    },
    {
        "category_name": "Гарніри",
        "name": "Гречана каша",
        "description": "Розсипчаста гречана каша",
        "price": "30.00",
        "image_url": "https://images.unsplash.com/photo-1594756202469-9ff9799b2e4e?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "preparation_time": 8,
        "calories": 150
    },
    {
        "category_name": "Гарніри",
        "name": "Рис відварний",
        "description": "Білий рис",
        "price": "30.00",
        "image_url": "https://images.unsplash.com/photo-1516684732162-798a0062be99?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 10,
        "calories": 140
    },
    {
        "category_name": "Гарніри",
        "name": "Овочі гриль",
        "description": "Асорті овочів на грилі",
        "price": "55.00",
        "image_url": "https://images.unsplash.com/photo-1607330289024-1aa6b8e386c9?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 4,
        "preparation_time": 12,
        "calories": 90
    },
    
    # Десерти (category_id будe 5)
    {
        "category_name": "Десерти",
        "name": "Тістечко Наполеон",
        "description": "Класичний Наполеон з заварним кремом",
        "price": "55.00",
        "image_url": "https://images.unsplash.com/photo-1565958011703-44f9829ba187?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "is_featured": True,
        "preparation_time": 5,
        "calories": 380
    },
    {
        "category_name": "Десерти",
        "name": "Чізкейк",
        "description": "Ніжний чізкейк з ягідним соусом",
        "price": "65.00",
        "image_url": "https://images.unsplash.com/photo-1524351199678-941a58a3df50?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "is_featured": True,
        "preparation_time": 5,
        "calories": 420
    },
    {
        "category_name": "Десерти",
        "name": "Тірамісу",
        "description": "Італійський десерт з сиром маскарпоне",
        "price": "70.00",
        "image_url": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 5,
        "calories": 450
    },
    {
        "category_name": "Десерти",
        "name": "Морозиво",
        "description": "3 кульки морозива на вибір",
        "price": "45.00",
        "image_url": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 4,
        "preparation_time": 3,
        "calories": 250
    },
    
    # Напої (category_id будe 6)
    {
        "category_name": "Напої",
        "name": "Кава еспресо",
        "description": "Класичний еспресо",
        "price": "35.00",
        "image_url": "https://images.unsplash.com/photo-1510591509098-f4fdc6d0ff04?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 1,
        "preparation_time": 3,
        "calories": 5
    },
    {
        "category_name": "Напої",
        "name": "Кава капучино",
        "description": "Еспресо з молочною пінкою",
        "price": "45.00",
        "image_url": "https://images.unsplash.com/photo-1572442388796-11668a67e53d?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 2,
        "is_featured": True,
        "preparation_time": 4,
        "calories": 120
    },
    {
        "category_name": "Напої",
        "name": "Чай чорний",
        "description": "Ароматний чорний чай",
        "price": "25.00",
        "image_url": "https://images.unsplash.com/photo-1564890369478-c89ca6d9cde9?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 3,
        "preparation_time": 5,
        "calories": 0
    },
    {
        "category_name": "Напої",
        "name": "Сік апельсиновий",
        "description": "Свіжовичавлений сік",
        "price": "55.00",
        "image_url": "https://images.unsplash.com/photo-1600271886742-f049cd451bba?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 4,
        "preparation_time": 3,
        "calories": 110
    },
    {
        "category_name": "Напої",
        "name": "Компот",
        "description": "Домашній компот з сухофруктів",
        "price": "20.00",
        "image_url": "https://images.unsplash.com/photo-1622597467836-f3285f2131b8?fit=crop&w=800&h=600",
        "is_available": True,
        "display_order": 5,
        "preparation_time": 2,
        "calories": 60
    },
]

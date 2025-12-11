from werkzeug.security import generate_password_hash
import csv
from faker import Faker
from datetime import datetime, timedelta, UTC
import random

num_users = 20000
num_products = 15000
num_purchases = 300000
num_categories = 15
num_feedback = 275000

max_tag_length = 30

Faker.seed(0)
fake = Faker()

def get_csv_writer(f):
    return csv.writer(f, dialect='unix')

#Handling getting sellers for product generation
def get_seller_ids():
    """Read Users.csv and return a list of user IDs who are sellers"""
    seller_ids = []
    with open('Users.csv', 'r') as f:
        reader = csv.reader(f)
        for row in reader:
             # row[0] is the id, row[7] is is_seller
            if len(row) > 7 and row[7] == 'true':
                seller_ids.append(int(row[0]))  # Convert to int since IDs are numbers
    return seller_ids

def gen_users():
    fake.unique.clear()
    with open('Users.csv', 'w') as f:
        
        writer = get_csv_writer(f)
        numOfSellers = 0
        # Tester
        writer.writerow(["0", "icecream@tastes.good", "pbkdf2:sha256:260000$1GvmeoAkcWb89TyU$5f711eafb243c1c1a884715dd9bd6d185f29ccd3dab59ad19cc201a7260091cb", "Joey", "Shmoey", "123 Ice Cream Lane", "100", "true"])
        
        print('Users...', end=' ', flush=True)
        for uid in range(num_users):
            if uid % 1000 == 0:
                print(f'{uid}', end=' ', flush=True)
            
            profile = fake.profile()

            # email = profile['mail']
            email = fake.unique.email()
            
            # Toggle to actually generate password. Hard-set for testing purposes
            plain_password = f'pass{uid}'
            password = generate_password_hash(plain_password, method='pbkdf2:sha256:1000')

            # password = "pbkdf2:sha256:260000$1GvmeoAkcWb89TyU$5f711eafb243c1c1a884715dd9bd6d185f29ccd3dab59ad19cc201a7260091cb"

            name_components = profile['name'].split(' ')

            firstname = name_components[0]

            lastname = name_components[-1]

            address = profile['address']

            balance = f'{str(fake.random_int(max=500))}.{fake.random_int(max=99):02}'

            is_seller = fake.random_element(elements=('true', 'false'))
            if is_seller: numOfSellers += 1
            # id, email, pass, first name, last name, address, balance, is_seller
            writer.writerow([uid + 1, email, password, firstname, lastname, address, balance, is_seller])
        print(f'{num_users} generated; {numOfSellers} of them are sellers.')
    return

def gen_categories():
    set_categories = [
        "Home",
        "Electronics",
        "Apparel",
        "Beauty",
        "Health and Personal Care",
        "Books",
        "Games and Toys",
        "Lawn and Garden",
        "Grocery",
        "Kids",
        "Outdoors",
        "Pets",
        "Miscellaneous",
        "Automotive",
        "Sports and Fitness",
        "Arts and Crafts"
    ]
    with open('Categories.csv', 'w') as f:
        writer = get_csv_writer(f)
        print("Categories...", end=' ', flush=True)
        for pid in range(num_categories):
            if pid % 10 == 0:
                print(f'{pid}', end=' ', flush=True)
            writer.writerow([pid, set_categories[pid]])
        print(f'{num_categories} generated.')
    
def gen_products():
    with open('Products.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Products...', end=' ', flush=True)
        for pid in range(num_products):
            if pid % 100 == 0:
                print(f'{pid}', end=' ', flush=True)
            
            random_name_length = random.randint(4,20)
            name = fake.sentence(nb_words=random_name_length)[:-1]

            random_desc_length = random.randint(20,120)
            description = fake.sentence(nb_words=random_desc_length)[:-1]

            random_category_length = random.randint(0, num_categories - 1)

            random_main_seller_id = random.randint(0, num_users - 1)

            # id, name, desc, cid, main_sid, review_count, review_score
            writer.writerow([pid, name, description, random_category_length, random_main_seller_id, 0, 0])
        print(f'{num_products} generated.')

def gen_productImageCsv():
    print('Images...', end=' ', flush=True)
    with open('ProductImages.csv', 'w') as f:
        with open('Products.csv', 'r') as r:
            reader = csv.reader(r)
            writer = get_csv_writer(f)
            curr_id = 0

            for row in reader:
                pid = int(row[0])
                first_letter_in_name = row[1][0].lower()
                
                # 4 images for each
                # id, pid, image_link, order_index
                writer.writerow([curr_id, pid, f'{first_letter_in_name}1.png', 0])
                curr_id += 1
                writer.writerow([curr_id, pid, f'{first_letter_in_name}2.png', 1])
                curr_id += 1
                writer.writerow([curr_id, pid, f'{first_letter_in_name}3.png', 2])
                curr_id += 1
                writer.writerow([curr_id, pid, f'{first_letter_in_name}4.png', 3])
                curr_id += 1
            print(f'{curr_id} generated.')

def gen_productTags():
    print('Tags for Products...', end=' ', flush=True)
    with open('ProductTags.csv', 'w') as f:
        with open('Products.csv', 'r') as r:
            reader = csv.reader(r)
            writer = get_csv_writer(f)
            curr_id = 0

            for row in reader:
                pid = int(row[0])
                
                # Randomly give 0-5 tags for product
                random_tag_list_size = random.randint(0,5)
                tag_set = set()
                for i in range(random_tag_list_size):
                    raw_tag = fake.word()[:max_tag_length]
                    # Remove punctuation to make sure delimiter wont break
                    random_tag = "".join(ch for ch in raw_tag if ch.isalnum())
                    # Fallback: ensure non-empty tag
                    if not random_tag:
                        random_tag = "tag"
                    if random_tag in tag_set:
                        continue
                    writer.writerow([curr_id, pid, random_tag])
                    tag_set.add(random_tag)
                    curr_id += 1
    print(f'{curr_id} generated.')

def gen_inventory():
    print('Inventory...', end=' ', flush=True)
    with open('Inventory.csv', 'w') as f:
        with open('Products.csv', 'r') as p:
            with open('Users.csv', 'r') as u:
                prod_reader = csv.reader(p)
                user_reader = csv.reader(u)
                inv_writer = get_csv_writer(f)
                curr_id = 0
                unique_pairs = set()  # use set for O(1) membership checks
                prod_pricing = {}

                # Progress tracker for main-seller inventory
                total_products = 0

                # generate inventory of main_sid
                for row in prod_reader:
                    total_products += 1
                    if total_products % 10000 == 0:
                        print(f"  Inventory main-seller progress: {total_products} products processed...", flush=True)
                    main_sid = int(row[4])

                    pid = int(row[0])

                    # skew to allow for a few sellers with quantity = 0
                    skew = random.randint(0,100)
                    if skew > 85: 
                        random_quantity = 0
                    else:
                        random_quantity = int((random.random() ** 3) * 100000)

                    price = f'{str(fake.random_int(max=1000))}.{fake.random_int(max=99):02}' 
                    
                    # id, sid, pid, quantity, price 
                    inv_writer.writerow([curr_id, main_sid, pid, random_quantity, price])
                    
                    curr_id += 1
                    unique_pairs.add((main_sid, pid))
                    prod_pricing[pid] = float(price)

                # generate inventory of secondary sellers
                seller_ids = []
                for row in user_reader:
                    uid = int(row[0]) # id
                    is_seller = row[7].lower() == "true" # is_seller
                    
                    if is_seller:
                        seller_ids.append(uid)

                # Progress tracker for secondary sellers
                seller_counter = 0
                for seller in seller_ids:
                    seller_counter += 1
                    if seller_counter % 2000 == 0:
                        print(f"  Secondary seller progress: {seller_counter} sellers processed...")
                    randomized_inventory_size = random.randint(0, 60)
                    
                    for i in range(randomized_inventory_size):
                        randomized_pid = random.randint(0, num_products - 1)
                        while ((seller, randomized_pid) in unique_pairs):
                            randomized_pid = random.randint(0, num_products - 1)

                        # less than main_sid as that is more than likely
                        random_quantity = int((random.random() ** 2) * 1000)

                        # Use gauss to be more around actual product price
                        main_price = prod_pricing[randomized_pid]
                        dev = main_price * 0.10
                        randomized_price = max(0.01, random.gauss(main_price, dev))

                        # id, sid, pid, quantity, price 
                        inv_writer.writerow([curr_id, seller, randomized_pid, random_quantity, randomized_price])
                        unique_pairs.add((seller, randomized_pid))
                        curr_id += 1
    print(f'{curr_id} generated.')

def gen_carts():
    # Optimized version — same output structure, much faster execution
    with open("Carts.csv", "w", newline="") as f:
        # Load inventory info once, keeping only stocked items
        with open("Inventory.csv", "r") as inv:
            inventory_reader = csv.reader(inv)
            inventory_ids = []
            inventory_qty = {}
            for row in inventory_reader:
                iid = int(row[0])
                qty = int(row[3])
                if qty > 0:  # skip zero-stock items exactly as original code does
                    inventory_ids.append(iid)
                    inventory_qty[iid] = qty

        writer = get_csv_writer(f)
        print("Carts...", end=" ", flush=True)

        # Main cart generation loop
        for uid in range(num_users):
            # Reduced logging frequency for major performance improvement
            if uid % 2000 == 0:
                print(uid, end=" ", flush=True)

            cart_size = fake.random_int(min=0, max=10)

            # NO while-loops — random.sample guarantees uniqueness
            # and perfectly matches original behavior of selecting distinct iids.
            if cart_size > 0 and len(inventory_ids) > 0:
                chosen_iids = random.sample(
                    inventory_ids, 
                    k=min(cart_size, len(inventory_ids))
                )
            else:
                chosen_iids = []

            for iid in chosen_iids:
                # Quantity selection still respects inventory stock limits
                max_qty = inventory_qty[iid]
                quantity = fake.random_int(min=1, max=max_qty)
                writer.writerow([uid, iid, quantity])

        print(f"{num_users} carts generated.")


def gen_purchases():
    print('Purchases...', end=' ', flush=True)
    with open('Purchases.csv', 'w') as p:
        writer = csv.writer(p, quoting=csv.QUOTE_MINIMAL)
        curr_id = 0

        for uid in range(num_users):
            for time in range(random.randint(4,20)): # number of order clusters
                randomized_puchase_size = random.randint(1,6) # number of orders in cluster

                curr_time = datetime.now(UTC)
                Mpast = timedelta(days=2*365)
                mpast = timedelta(minutes=1)
                time_purchased = curr_time - (mpast + (Mpast-mpast) * random.random())
                shipping_status = 'Pending'
                delivery_date = None
                
                since_purchased = (curr_time - time_purchased).days
                if since_purchased > 7:
                    shipping_status = 'Delivered'
                    delivery_date = time_purchased + timedelta(days = random.randint(3,7))
                elif since_purchased > 2:
                    shipping_status = 'Shipped'
                else:
                    shipping_status = 'Pending'
                
                for rand in range(randomized_puchase_size):
                    randomized_pid = random.randint(0, num_products - 1)

                    # id, uid, pid, time_purchased, shipping_status, delivery_date
                    writer.writerow([curr_id, uid, randomized_pid, time_purchased, shipping_status, delivery_date])
                    curr_id += 1
    print(f'{curr_id} generated.')

def gen_product_feedback(num_feedback, available_pids):
    # First, build a set of valid (uid, pid) pairs from actual purchases
    print('Product Feedback...', end=' ', flush=True)
    print('Loading purchases...', end=' ', flush=True)
    
    purchased_pairs = set()  # Set of (uid, pid) tuples representing actual purchases
    
    # Read Purchases.csv to get purchase records
    try:
        with open('Purchases.csv', 'r') as p:
            purchase_reader = csv.reader(p)
            for row in purchase_reader:
                if len(row) >= 3:
                    uid = int(row[1])  # uid is in column 1
                    pid = int(row[2])   # pid is in column 2
                    purchased_pairs.add((uid, pid))
    except FileNotFoundError:
        print('Warning: Purchases.csv not found. Skipping purchase-based feedback generation.')
        return
    
    # Also check OrderItems.csv for purchases through the order system
    try:
        # First, read Orders.csv to build a mapping of order_id -> buyer_id
        orders_dict = {}
        try:
            with open('Orders.csv', 'r') as ord:
                orders_reader = csv.reader(ord)
                for row in orders_reader:
                    if len(row) >= 2:
                        order_id = int(row[0])  # id (order_id)
                        buyer_id = int(row[1])  # buyer_id
                        orders_dict[order_id] = buyer_id
        except FileNotFoundError:
            pass  # Orders.csv might not exist yet
        
        # Now read OrderItems and match with orders
        with open('OrderItems.csv', 'r') as o:
            order_reader = csv.reader(o)
            for row in order_reader:
                if len(row) >= 7:
                    order_id = int(row[0])  # order_id
                    product_id = int(row[3])  # product_id
                    status = row[6] if len(row) > 6 else 'pending'  # status
                    
                    # Only count non-canceled orders
                    if status.lower() != 'canceled' and order_id in orders_dict:
                        buyer_id = orders_dict[order_id]
                        purchased_pairs.add((buyer_id, product_id))
    except FileNotFoundError:
        pass  # OrderItems.csv might not exist, that's okay
    
    print(f'Found {len(purchased_pairs)} purchase records.', end=' ', flush=True)
    
    if len(purchased_pairs) == 0:
        print('No purchases found. Cannot generate product feedback.')
        return
    
    # Convert to list for random selection
    purchased_list = list(purchased_pairs)
    
    # Assign each product a "true mean rating"
    product_quality = {}
    for pid in available_pids:
        # weighted distribution of product quality
        r = random.random()
        if r < 0.1:        # 10% terrible products
            mean_rating = random.uniform(1.2, 2.3)
        elif r < 0.7:      # 60% average / good
            mean_rating = random.uniform(2.8, 4.2)
        else:              # 30% great products
            mean_rating = random.uniform(4.3, 4.8)
        product_quality[pid] = mean_rating

    # Track which (uid, pid) pairs already have feedback to avoid duplicates
    # (since database has UNIQUE constraint on (uid, pid))
    feedback_given = set()
    
    # Limit num_feedback to the number of available purchase pairs
    max_possible_feedback = min(num_feedback, len(purchased_pairs))
    
    with open('ProductFeedback.csv', 'w') as f:
        writer = get_csv_writer(f)
        feedback_id = 0
        attempts = 0
        max_attempts = max_possible_feedback * 10  # Prevent infinite loop
        
        while feedback_id < max_possible_feedback and attempts < max_attempts:
            attempts += 1
            if feedback_id % 2000 == 0:
                print(f'{feedback_id}...', end=' ', flush=True)
            
            # Randomly select a purchase pair
            uid, pid = random.choice(purchased_list)
            
            # Skip if this user already reviewed this product (UNIQUE constraint)
            if (uid, pid) in feedback_given:
                continue
            
            # sample rating around product_quality[pid]
            base = product_quality.get(pid, 3.0)  # Default to 3.0 if product not in quality dict
            rating = int(random.gauss(base, 0.6))  # add some noise
            
            # clamp to 1–5
            rating = max(1, min(5, rating))
            
            review_text = fake.paragraph(nb_sentences=fake.random_int(min=1, max=4))
            time_submitted = fake.date_time()
            
            writer.writerow([feedback_id, uid, pid, rating, review_text, time_submitted])
            feedback_given.add((uid, pid))
            feedback_id += 1

        if feedback_id < num_feedback:
            print(f'{feedback_id} generated (limited by {len(purchased_pairs)} available purchases, requested {num_feedback})')
        else:
            print(f'{feedback_id} generated (from {len(purchased_pairs)} possible purchases)')

def gen_seller_feedback(num_feedback, available_seller_ids):    
    if not available_seller_ids:
        print("Warning: No sellers found in Users.csv!")
        return

    with open('SellerFeedback.csv', 'w') as f:
        # Assign each seller a "true mean rating" using marketplace-skewed weighting
        seller_quality = {}
        for sid in available_seller_ids:
            r = random.random()
            if r < 0.60:        # 60% excellent sellers
                mean_rating = random.uniform(4.5, 4.9)
            elif r < 0.90:      # next 30% good sellers
                mean_rating = random.uniform(4.0, 4.4)
            elif r < 0.98:      # 8% mediocre sellers
                mean_rating = random.uniform(3.0, 3.8)
            else:               # 2% poor sellers
                mean_rating = random.uniform(1.5, 2.8)
            seller_quality[sid] = mean_rating
        writer = get_csv_writer(f)
        print('Seller Feedback...', end=' ', flush=True)
        for id in range(num_feedback):
            if id % 2000 == 0:
                print(f'{id}...', end=' ')
            uid = fake.random_int(min=0, max=num_users)
            sid = fake.random_element(elements=available_seller_ids)
            # Sample rating around seller-specific mean rating
            base = seller_quality[sid]
            rating = int(random.gauss(base, 0.4))  # less noise than products
            rating = max(1, min(5, rating))        # clamp to 1–5
            review_text = fake.paragraph(nb_sentences=fake.random_int(min=1, max=4))
            time_submitted = fake.date_time()
            writer.writerow([uid, sid, rating, review_text, time_submitted])
        print(f'{num_feedback} generated')
    return


# UNMARK WHEN CREATED
gen_users()
gen_categories()
gen_products()
gen_productImageCsv()
gen_productTags()
gen_inventory()
gen_carts()
gen_purchases()
available_seller_ids = get_seller_ids()  
available_pids = list(range(num_products))  # Or read from Products.csv if needed
gen_product_feedback(num_feedback, available_pids)
gen_seller_feedback(num_feedback, available_seller_ids)
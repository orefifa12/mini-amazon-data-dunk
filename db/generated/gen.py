from werkzeug.security import generate_password_hash
import csv
from faker import Faker
import random

num_users = 100
num_products = 2000
num_purchases = 2500
num_categories = 15

Faker.seed(0)
fake = Faker()

def get_csv_writer(f):
    return csv.writer(f, dialect='unix')

def gen_users():
    with open('Users.csv', 'w') as f:
        
        writer = get_csv_writer(f)
        numOfSellers = 0
        # Tester
        writer.writerow(["0", "icecream@tastes.good", "pbkdf2:sha256:260000$1GvmeoAkcWb89TyU$5f711eafb243c1c1a884715dd9bd6d185f29ccd3dab59ad19cc201a7260091cb", "Joey", "Shmoey", "123 Ice Cream Lane", "100", "true"])
        print('Users...', end=' ', flush=True)
        for uid in range(num_users):
            if uid % 10 == 0:
                print(f'{uid}', end=' ', flush=True)

            profile = fake.profile()

            email = profile['mail']

            plain_password = f'pass{uid}'

            password = generate_password_hash(plain_password)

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

def gen_carts():
    with open("Carts.csv", "w", newline="") as f:
        writer = get_csv_writer(f)
        print("Carts...", end=" ", flush=True)

        inventory_ids = [row["iid"] for row in inventory_rows]
        inventory_qty  = {row["iid"]: row["quantity"] for row in inventory_rows}

        for uid in range(num_users):
            if uid % 10 == 0:
                print(uid, end=" ", flush=True)

            cart_size = fake.random_int(min=0, max=10)

            used_iids = set()

            for _ in range(cart_size):
                iid = fake.random_element(elements=inventory_ids)
                while iid in used_iids:
                    iid = fake.random_element(elements=inventory_ids)

                used_iids.add(iid)

                stock = inventory_qty[iid]

                # skip items with zero stock
                if stock <= 0:
                    continue

                # quantity must be <= available stock
                quantity = fake.random_int(min=1, max=stock)

                writer.writerow([uid, iid, quantity])

        print(f"{num_users} carts generated.")


# UNMARK WHEN CREATED
# def gen_purchases(num_purchases, available_pids):
#     with open('Purchases.csv', 'w') as f:
#         writer = get_csv_writer(f)
#         print('Purchases...', end=' ', flush=True)
#         for id in range(num_purchases):
#             if id % 100 == 0:
#                 print(f'{id}', end=' ', flush=True)
#             uid = fake.random_int(min=0, max=num_users-1)
#             pid = fake.random_element(elements=available_pids)
#             time_purchased = fake.date_time()
#             writer.writerow([id, uid, pid, time_purchased])
#         print(f'{num_purchases} generated')
#     return

# UNMARK WHEN CREATED
# def gen_feedback(num_feedback, available_pids):
#     with open('Feedback.csv', 'w') as f:
#         writer = get_csv_writer(f)
#         print('Feedback...', end=' ', flush=True)
#         for id in range(num_feedback):
#             if id % 100 == 0:
#                 print(f'{id}', end=' ', flush=True)
#             uid = fake.random_int(min=0, max=num_users-1)
#             pid = fake.random_element(elements=available_pids)
#             rating = fake.random_int(min=1, max=5)
#             review_text = fake.paragraph(nb_sentences=fake.random_int(min=1, max=4))
#             time_submitted = fake.date_time()
#             writer.writerow([id, uid, pid, rating, review_text, time_submitted])
#         print(f'{num_feedback} generated')
#     return

# UNMARK WHEN CREATED
gen_users()
gen_categories()
gen_products()
gen_productImageCsv()
gen_carts()
# available_pids = gen_products(num_products)
# gen_purchases(num_purchases, available_pids)
# gen_feedback(num_feedback, available_pids)

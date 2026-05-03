import json
from datetime import datetime
from collections import deque

# =======================
# MODELS
# =======================

class Account:
    def __init__(self, account_id, owner, balance=0.0):
        self.account_id = account_id
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.balance += amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        self.balance -= amount

    def to_dict(self):
        return {
            "account_id": self.account_id,
            "owner": self.owner,
            "balance": self.balance,
            "type": self.__class__.__name__
        }

    @staticmethod
    def from_dict(data):
        acc_type = data.get("type", "Account")
        if acc_type == "CheckingAccount":
            return CheckingAccount(data["account_id"], data["owner"], data["balance"])
        elif acc_type == "SavingsAccount":
            return SavingsAccount(data["account_id"], data["owner"], data["balance"])
        elif acc_type == "CreditAccount":
            return CreditAccount(data["account_id"], data["owner"], data["balance"], data.get("credit_limit", 1000.0))
        else:
            return Account(data["account_id"], data["owner"], data["balance"])

class CheckingAccount(Account): pass
class SavingsAccount(Account): pass

class CreditAccount(Account):
    def __init__(self, account_id, owner, balance=0.0, credit_limit=1000.0):
        super().__init__(account_id, owner, balance)
        self.credit_limit = credit_limit

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        if amount > self.balance + self.credit_limit:
            raise ValueError("Credit limit exceeded")
        self.balance -= amount

    def to_dict(self):
        data = super().to_dict()
        data["credit_limit"] = self.credit_limit
        return data

class Transaction:
    def __init__(self, tx_type, amount, source=None, target=None):
        self.tx_type = tx_type
        self.amount = amount
        self.source = source
        self.target = target
        self.timestamp = datetime.now()

    def to_dict(self):
        return {
            "tx_type": self.tx_type,
            "amount": self.amount,
            "source": self.source,
            "target": self.target,
            "timestamp": self.timestamp.isoformat()
        }

    @staticmethod
    def from_dict(data):
        tx = Transaction(data["tx_type"], data["amount"], data["source"], data["target"])
        tx.timestamp = datetime.fromisoformat(data["timestamp"])
        return tx

class TransactionQueue:
    def __init__(self, max_size=100):
        self.queue = deque(maxlen=max_size)

    def add(self, tx):
        self.queue.append(tx)

    def all(self):
        return list(self.queue)

    def filter_by_type(self, tx_type):
        return [tx for tx in self.queue if tx.tx_type.lower() == tx_type.lower()]

    def filter_by_date(self, start, end):
        return [tx for tx in self.queue if start <= tx.timestamp <= end]

# =======================
# CONTROLLER
# =======================

class BankController:
    def __init__(self, file_name="accounts.json"):
        self.accounts = {}
        self.transactions = TransactionQueue()
        self.file_name = file_name
        self.load()

    def create_account(self, acc_type, acc_id, owner):
        if acc_id in self.accounts:
            raise ValueError(f"Account ID '{acc_id}' already exists")
        if acc_type == "checking":
            acc = CheckingAccount(acc_id, owner)
        elif acc_type == "savings":
            acc = SavingsAccount(acc_id, owner)
        elif acc_type == "credit":
            acc = CreditAccount(acc_id, owner)
        else:
            raise ValueError("Invalid account type")
        self.accounts[acc_id] = acc
        self.save()

    def deposit(self, acc_id, amount):
        if acc_id not in self.accounts:
            raise ValueError(f"Account ID '{acc_id}' does not exist")
        self.accounts[acc_id].deposit(amount)
        self.transactions.add(Transaction("deposit", amount, target=acc_id))
        self.save()

    def withdraw(self, acc_id, amount):
        if acc_id not in self.accounts:
            raise ValueError(f"Account ID '{acc_id}' does not exist")
        self.accounts[acc_id].withdraw(amount)
        self.transactions.add(Transaction("withdraw", amount, source=acc_id))
        self.save()

    def transfer(self, src_id, tgt_id, amount):
        if src_id not in self.accounts:
            raise ValueError(f"Source account ID '{src_id}' does not exist")
        if tgt_id not in self.accounts:
            raise ValueError(f"Target account ID '{tgt_id}' does not exist")
        if src_id == tgt_id:
            raise ValueError("Cannot transfer to the same account")
        self.accounts[src_id].withdraw(amount)
        self.accounts[tgt_id].deposit(amount)
        self.transactions.add(Transaction("transfer", amount, src_id, tgt_id))
        self.save()

    def get_balance(self, acc_id):
        if acc_id not in self.accounts:
            raise ValueError(f"Account ID '{acc_id}' does not exist")
        return self.accounts[acc_id].balance

    def save(self):
        data = {
            "accounts": [acc.to_dict() for acc in self.accounts.values()],
            "transactions": [tx.to_dict() for tx in self.transactions.all()]
        }
        with open(self.file_name, "w") as f:
            json.dump(data, f, indent=4)

    def load(self):
        try:
            with open(self.file_name, "r") as f:
                data = json.load(f)
            for acc_data in data.get("accounts", []):
                acc = Account.from_dict(acc_data)
                self.accounts[acc.account_id] = acc
            for tx_data in data.get("transactions", []):
                self.transactions.add(Transaction.from_dict(tx_data))
        except FileNotFoundError:
            pass

# =======================
# VIEW
# =======================

class ConsoleView:
    def menu(self):
        print("\n=== Bank System ===")
        print("1. Create account")
        print("2. Deposit")
        print("3. Withdraw")
        print("4. Transfer")
        print("5. Balance")
        print("6. Show all transactions")
        print("7. Filter by type")
        print("8. Filter by date")
        print("0. Exit")
        print("Type 'cancel' anytime to cancel operation")

    def input(self, msg):
        value = input(msg).strip()
        if value.lower() == "cancel":
            raise KeyboardInterrupt("Operation cancelled")
        return value

    def show(self, msg):
        print(msg)

# =======================
# MAIN
# =======================

def main():
    controller = BankController()
    view = ConsoleView()

    while True:
        view.menu()
        try:
            choice = view.input("Select option: ")
            if choice == "":
                view.show("Please enter a number")
                continue

            if choice == "1":
                t = view.input("Type (checking/savings/credit): ")
                i = view.input("Account ID: ")
                o = view.input("Owner: ")
                controller.create_account(t, i, o)
                view.show("Account created")

            elif choice == "2":
                i = view.input("Account ID: ")
                a = float(view.input("Amount: "))
                controller.deposit(i, a)
                view.show("Deposit successful")

            elif choice == "3":
                i = view.input("Account ID: ")
                a = float(view.input("Amount: "))
                controller.withdraw(i, a)
                view.show("Withdraw successful")

            elif choice == "4":
                s = view.input("Source ID: ")
                t = view.input("Target ID: ")
                a = float(view.input("Amount: "))
                controller.transfer(s, t, a)
                view.show("Transfer successful")

            elif choice == "5":
                i = view.input("Account ID: ")
                view.show(f"Balance: {controller.get_balance(i)}")

            # === Show all transactions ===
            elif choice == "6":
                for tx in controller.transactions.all():
                    src = tx.source if tx.source else "-"
                    tgt = tx.target if tx.target else "-"
                    view.show(f"{tx.timestamp} | {tx.tx_type} | {tx.amount} | Source: {src} | Target: {tgt}")

            # === Filter by type ===
            elif choice == "7":
                t = view.input("Enter type (deposit/withdraw/transfer): ")
                results = controller.transactions.filter_by_type(t)
                for tx in results:
                    src = tx.source if tx.source else "-"
                    tgt = tx.target if tx.target else "-"
                    view.show(f"{tx.timestamp} | {tx.tx_type} | {tx.amount} | Source: {src} | Target: {tgt}")

            # === Filter by date ===
            elif choice == "8":
                start_str = view.input("Start date (DD-MM-YYYY): ")
                end_str = view.input("End date (DD-MM-YYYY): ")
                try:
                    start = datetime.strptime(start_str, "%d-%m-%Y")
                    end = datetime.strptime(end_str, "%d-%m-%Y")
                    if start > end:
                        raise ValueError("Start date cannot be after end date")
                except ValueError as ve:
                    view.show(f"Date format error: {ve}")
                    continue
                results = controller.transactions.filter_by_date(start, end)
                for tx in results:
                    src = tx.source if tx.source else "-"
                    tgt = tx.target if tx.target else "-"
                    view.show(f"{tx.timestamp} | {tx.tx_type} | {tx.amount} | Source: {src} | Target: {tgt}")

            elif choice == "0":
                break
            else:
                view.show("Invalid option")

        except KeyboardInterrupt:
            view.show("\nOperation cancelled")
        except Exception as e:
            view.show(f"Error: {e}")

if __name__ == "__main__":
    main()
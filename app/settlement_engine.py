from app.currency_utils import round_rupees


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount = round_rupees(expense["amount"])
        participants = expense["participants"] or list(members)
        total_paise = int(round(amount * 100))
        if total_paise % 100 == 0:
            base_rupees, remainder = divmod(total_paise // 100, len(participants))
            base = base_rupees * 100
            share_extra = 100
        else:
            base, remainder = divmod(total_paise, len(participants))
            share_extra = 1
        balances[expense["payer"]] += total_paise
        for index, person in enumerate(participants):
            balances[person] -= base + (share_extra if index < remainder else 0)
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(-balances[name], name) for name in members if balances[name] < 0]
    creditors = [(balances[name], name) for name in members if balances[name] > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        rendered = f"{paid // 100}.{paid % 100:02d}"
        transfers.append({"from": debtor, "to": creditor, "amount": rendered})
        owed -= paid
        due -= paid
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers

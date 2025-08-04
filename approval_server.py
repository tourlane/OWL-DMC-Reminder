from flask import Flask, request, render_template_string
import json
import os

APPROVAL_STORE_FILE = 'approved_suppliers.json'

app = Flask(__name__)

@app.route('/approve')
def approve():
    supplier = request.args.get('supplier')
    email = request.args.get('email')

    if not supplier or not email:
        return "Missing supplier or email parameter.", 400

    # Load existing approvals
    if os.path.exists(APPROVAL_STORE_FILE):
        with open(APPROVAL_STORE_FILE, 'r') as f:
            approvals = json.load(f)
    else:
        approvals = {}

    # Update approval
    approvals[supplier] = {
        "email": email,
        "approved": True
    }

    # Save updated approvals
    with open(APPROVAL_STORE_FILE, 'w') as f:
        json.dump(approvals, f, indent=2)

    # Confirmation HTML
    return render_template_string("""
        <h2 style="color: green;">✅ Approval received!</h2>
        <p>You approved sending a reminder to <strong>{{ supplier }}</strong>.</p>
    """, supplier=supplier)

if __name__ == '__main__':
    app.run(debug=True)

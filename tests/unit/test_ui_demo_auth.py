from ui.demo_auth import authenticate


def test_customer_login_returns_customer_profile():
    user = authenticate("Customer", "CUST-1024", "1234")

    assert user is not None
    assert user.role == "customer"
    assert user.display_name == "Customer CUST-1024"
    assert user.api_key == "demo-customer-key"


def test_staff_login_returns_expected_role_and_internal_key():
    analyst = authenticate("Staff", "analyst1", "Analyst@123")
    auditor = authenticate("Staff", "auditor1", "Auditor@123")

    assert analyst is not None
    assert analyst.role == "analyst"
    assert analyst.api_key == "demo-analyst-key"
    assert auditor is not None
    assert auditor.role == "auditor"
    assert auditor.api_key == "demo-auditor-key"


def test_invalid_credentials_are_rejected_without_a_user():
    assert authenticate("Customer", "CUST-1024", "9999") is None
    assert authenticate("Staff", "analyst1", "wrong") is None
    assert authenticate("Staff", "unknown", "Analyst@123") is None

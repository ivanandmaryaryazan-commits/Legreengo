"""Install the Pet demo extension after the existing Flask application loads."""
def post_worker_init(worker):
    import app as community
    from pet_demo_roles import install
    install(community)

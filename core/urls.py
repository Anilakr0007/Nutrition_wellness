from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("shop/", views.shop, name="shop"),
    path("shop/<slug:slug>/", views.product_detail, name="product_detail"),
    path("shop/<slug:slug>/add-to-bag/", views.add_cart_item, name="add_cart_item"),
    path("shop/<slug:slug>/wishlist/", views.toggle_wishlist, name="toggle_wishlist"),
    path("cart/", views.cart, name="cart"),
    path("cart/items/<int:item_id>/update/", views.update_cart_item_view, name="update_cart_item"),
    path("cart/items/<int:item_id>/remove/", views.remove_cart_item, name="remove_cart_item"),
    path("checkout/", views.checkout, name="checkout"),
    path(
        "orders/<uuid:public_id>/return/",
        views.order_return_request,
        name="order_return_request",
    ),
    path("orders/<uuid:public_id>/", views.order_detail, name="order_detail"),
    path("account/orders/", views.order_history, name="order_history"),
    path("account/addresses/", views.address_book, name="address_book"),
    path("account/addresses/<int:address_id>/delete/", views.delete_address, name="delete_address"),
    path("account/addresses/<int:address_id>/default/", views.set_default_address, name="set_default_address"),
    path("account/wishlist/", views.wishlist, name="wishlist"),
    path("account/signup/", views.signup, name="signup"),
    path("account/login/", views.CustomerLoginView.as_view(), name="login"),
    path("account/logout/", views.CustomerLogoutView.as_view(), name="logout"),
    path("account/", views.account, name="account"),
    path("staff/reports/", views.staff_reports, name="staff_reports"),
    path("about/", views.about, name="about"),
    path("science/", views.science, name="science"),
    path("ingredients/<slug:slug>/", views.ingredient_detail, name="ingredient_detail"),
    path("blog/", views.blog, name="blog"),
    path("blog/<slug:slug>/", views.article_detail, name="article_detail"),
    path("faq/", views.faq, name="faq"),
    path("contact/", views.contact, name="contact"),
    path("pages/<slug:slug>/", views.content_page, name="content_page"),
    path("health/", views.health, name="health"),
    path("ready/", views.readiness, name="readiness"),
]

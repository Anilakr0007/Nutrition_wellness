from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.db.models import Q

from .models import Category, Product


def home(request):
    products = Product.objects.filter(is_active=True).select_related("category")[:4]
    categories = Category.objects.filter(
        products__is_active=True,
    ).distinct()
    return render(
        request,
        "home.html",
        {"featured_products": products, "categories": categories},
    )


def shop(request):
    products = Product.objects.filter(is_active=True).select_related("category")
    categories = Category.objects.filter(products__is_active=True).distinct()

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(summary__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    category_slug = request.GET.get("category", "").strip()
    if category_slug:
        products = products.filter(category__slug=category_slug)

    sort = request.GET.get("sort", "name")
    sort_options = {
        "name": "name",
        "price_asc": "price",
        "price_desc": "-price",
        "newest": "-created_at",
    }
    if sort not in sort_options:
        sort = "name"
    products = products.order_by(sort_options[sort], "name")

    page_obj = Paginator(products, 9).get_page(request.GET.get("page"))
    return render(
        request,
        "shop.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "selected_category": category_slug,
            "query": query,
            "sort": sort,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .select_related("category")[:3]
    )
    return render(
        request,
        "product_detail.html",
        {"product": product, "related_products": related_products},
    )


def health(request):
    return JsonResponse({"status": "ok"})

"""Public discovery and deterministic ranking; no booking or payment side effects."""

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from accounts.serializers import StrictSerializer

from . import availability
from .models import Category, Condition, Neighborhood, SearchPolicy, VehicleListing
from .serializers import ListingOptionsSerializer, PublicListingSerializer


class RentalQuerySerializer(StrictSerializer):
    pickup_date = serializers.DateField(required=False)
    pickup_time = serializers.TimeField(default=time(9))
    return_date = serializers.DateField(required=False)
    driver = serializers.ChoiceField(
        choices=["any", "with_driver", "without_driver"], default="any"
    )

    def validate(self, data):
        return validate_rental_dates(data, self.context.get("now") or timezone.now())


class SearchQuerySerializer(RentalQuerySerializer):
    neighborhood = serializers.IntegerField(min_value=1, required=False)
    categories = serializers.CharField(required=False, max_length=100)
    conditions = serializers.CharField(required=False, max_length=100)
    fuel_types = serializers.CharField(required=False, max_length=100)
    transmission = serializers.ChoiceField(
        choices=VehicleListing.Transmission.choices, required=False
    )
    min_seats = serializers.IntegerField(min_value=1, max_value=99, required=False)
    min_year = serializers.IntegerField(min_value=1886, max_value=9999, required=False)
    min_total = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False
    )
    max_total = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False
    )
    sort = serializers.ChoiceField(
        choices=["recommended", "price", "newest"], default="recommended"
    )
    page = serializers.IntegerField(min_value=1, default=1)

    def validate(self, data):
        for key, choices in (
            ("categories", Category.values),
            ("conditions", Condition.values),
            ("fuel_types", VehicleListing.FuelType.values),
        ):
            if key in data and any(x not in choices for x in data[key].split(",")):
                raise serializers.ValidationError({key: "Choose supported options."})
        data = super().validate(data)
        policy = self.context.get("policy") or search_policy()
        if data.get("min_total", 0) > data.get("max_total", Decimal("999999999999")):
            raise serializers.ValidationError(
                {"max_total": "Maximum must be at least the minimum."}
            )
        if "neighborhood" not in data and policy.default_neighborhood_id:
            data["neighborhood"] = policy.default_neighborhood_id
        if (
            data.get("neighborhood")
            and not Neighborhood.objects.filter(
                pk=data["neighborhood"], is_active=True, zone__is_active=True
            ).exists()
        ):
            raise serializers.ValidationError({"neighborhood": "Choose an active neighborhood."})
        return data


def validate_rental_dates(data, now):
    data.setdefault("pickup_date", now.astimezone(availability.ETHIOPIA).date() + timedelta(days=2))
    try:
        data.setdefault("return_date", data["pickup_date"] + timedelta(days=1))
    except OverflowError:
        raise serializers.ValidationError({"pickup_date": "Choose an earlier date."}) from None
    days = (data["return_date"] - data["pickup_date"]).days
    if not 1 <= days <= availability.MAX_RENTAL_DAYS:
        raise serializers.ValidationError(
            {"return_date": "Choose a return date 1–366 days after pickup."}
        )
    if data["pickup_time"].second or data["pickup_time"].microsecond:
        raise serializers.ValidationError({"pickup_time": "Use hours and minutes only."})
    if datetime.combine(data["pickup_date"], data["pickup_time"], availability.ETHIOPIA) <= now:
        raise serializers.ValidationError({"pickup_date": "Choose a future pickup time."})
    return data


class NeighborhoodChoiceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class ResolvedRentalSerializer(serializers.Serializer):
    pickup_date = serializers.DateField()
    pickup_time = serializers.TimeField(format="%H:%M")
    return_date = serializers.DateField()
    return_time = serializers.TimeField(format="%H:%M")
    days = serializers.IntegerField()
    driver = serializers.CharField()


class ResolvedSearchSerializer(ResolvedRentalSerializer):
    neighborhood = serializers.IntegerField(allow_null=True)
    sort = serializers.CharField()


class RentalSummarySerializer(serializers.Serializer):
    rental = ResolvedRentalSerializer()
    total_without_driver = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )
    total_with_driver = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    available = serializers.BooleanField()
    reservation_checks_integrated = serializers.BooleanField()


class SearchOptionsSerializer(ListingOptionsSerializer):
    neighborhoods = NeighborhoodChoiceSerializer(many=True)
    defaults = ResolvedSearchSerializer()


class SearchItemSerializer(serializers.Serializer):
    car = PublicListingSerializer()
    total_without_driver = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )
    total_with_driver = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    ranking_total = serializers.DecimalField(max_digits=14, decimal_places=2)
    location_match = serializers.CharField()


class SearchResultSerializer(serializers.Serializer):
    search = ResolvedSearchSerializer()
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    results = SearchItemSerializer(many=True)
    reservation_checks_integrated = serializers.BooleanField()


def search_policy():
    return (
        SearchPolicy.objects.select_related("default_neighborhood__zone").first() or SearchPolicy()
    )


def resolved(data):
    return {key: data[key] for key in ("pickup_date", "pickup_time", "return_date", "driver")} | {
        "sort": data.get("sort", "recommended"),
        "neighborhood": data.get("neighborhood"),
        "return_time": data["pickup_time"],
        "days": (data["return_date"] - data["pickup_date"]).days,
    }


def rental_summary(car, data, *, gap=None, now=None):
    """Read-only schedule/price evaluation shared by discovery and details."""
    query = resolved(data)
    pickup = datetime.combine(data["pickup_date"], data["pickup_time"], availability.ETHIOPIA)
    saved = getattr(car, "availability", None)
    schedule = availability.Schedule(
        saved.mode if saved else "every_day",
        tuple(i for i in range(7) if saved and saved.weekday_mask & (1 << i)),
        frozenset(block.date for block in car.date_blocks.all()),
    )
    commitments = availability.get_commitments(car)
    gap = availability.get_policy().gap_hours if gap is None else gap
    totals = {}
    for option in ("without_driver", "with_driver"):
        total = None
        if data["driver"] in ("any", option) and getattr(car, f"offers_{option}"):
            result = availability.evaluate(
                schedule,
                pickup,
                query["days"],
                option == "with_driver",
                gap,
                commitments=commitments,
                now=now,
            )
            if result["available"]:
                total = getattr(car, f"price_{option}") * query["days"]
        totals[f"total_{option}"] = total
    return {
        "rental": query,
        **totals,
        "available": any(value is not None for value in totals.values()),
        "reservation_checks_integrated": commitments.integrated,
    }


def search(data, *, policy=None, now=None):
    policy = policy or search_policy()
    now = now or timezone.now()
    query = resolved(data)
    neighborhoods = list(Neighborhood.objects.select_related("zone"))
    by_id = {n.pk: n for n in neighborhoods}
    # Transitional lookup only: no inference of distance, no rewriting owner free text.
    by_name = {(n.city.strip().lower(), n.name.strip().lower()): n for n in neighborhoods}
    selected = by_id.get(data.get("neighborhood"))
    candidates = (
        VehicleListing.objects.public()
        .select_related("owner", "promotion", "availability", "managed_neighborhood")
        .prefetch_related("photos", "date_blocks")
    )
    for parameter, field in (
        ("categories", "category"),
        ("conditions", "condition"),
        ("fuel_types", "fuel_type"),
    ):
        if data.get(parameter):
            candidates = candidates.filter(**{f"{field}__in": data[parameter].split(",")})
    for parameter, field in (
        ("min_seats", "seats__gte"),
        ("min_year", "model_year__gte"),
        ("transmission", "transmission"),
    ):
        if parameter in data:
            candidates = candidates.filter(**{field: data[parameter]})
    gap = availability.get_policy().gap_hours
    rows = []
    integrated = True
    for car in candidates:
        summary = rental_summary(car, data, gap=gap, now=now)
        integrated = integrated and summary["reservation_checks_integrated"]
        totals = {
            option: summary[f"total_{option}"] for option in ("without_driver", "with_driver")
        }
        prices = [p for p in totals.values() if p is not None]
        if not prices:
            continue
        total = min(prices)
        if total < data.get("min_total", 0) or total > data.get(
            "max_total", Decimal("999999999999")
        ):
            continue
        location = by_id.get(car.managed_neighborhood_id) or by_name.get(
            (car.city.strip().lower(), car.neighborhood.strip().lower())
        )
        match, location_score = "other", Decimal(30)
        if selected and location:
            if selected.pk == location.pk:
                match, location_score = "same_neighborhood", Decimal(100)
            elif selected.zone_id == location.zone_id:
                match, location_score = "same_area", Decimal(70)
        rows.append(
            {
                "car": car,
                "total_without_driver": totals["without_driver"],
                "total_with_driver": totals["with_driver"],
                "ranking_total": total,
                "location_match": match,
                "location_score": location_score,
            }
        )
    cheapest = min((row["ranking_total"] for row in rows), default=Decimal(0))
    for row in rows:
        car = row["car"]
        row["price_score"] = cheapest / row["ranking_total"] * 100
        row["condition_score"] = Decimal({"excellent": 100, "good": 75, "fair": 50}[car.condition])
        row["bonus"] = getattr(getattr(car, "promotion", None), "bonus", 0)
        row["score"] = (
            row["location_score"] * policy.location_weight
            + row["price_score"] * policy.price_weight
            + row["condition_score"] * policy.condition_weight
        ) / 100 + row["bonus"]
    sort = data["sort"]
    rows.sort(
        key=lambda row: (
            row["ranking_total"]
            if sort == "price"
            else -row["car"].model_year
            if sort == "newest"
            else -row["score"],
            str(row["car"].pk),
        )
    )
    count = len(rows)
    page = data["page"]
    # Explicit page numbers, never absolute backend pagination links.
    return {
        "search": query,
        "count": count,
        "page": page,
        "page_size": 20,
        "results": rows[(page - 1) * 20 : page * 20],
        "reservation_checks_integrated": bool(count) and integrated,
    }

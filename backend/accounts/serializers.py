from rest_framework import serializers

from .models import Account, EmailChallenge, LoginCredential


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError(
                {"non_field_errors": ["Unsupported fields supplied."]}
            )
        return super().to_internal_value(data)


class PhoneField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=64, required=False, allow_blank=True, **kwargs)

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        if not value:
            return ""
        if sum(character.isdecimal() for character in value) < 2:
            raise serializers.ValidationError(
                "Enter a phone number containing at least two digits."
            )
        return value


class ProfileUpdateSerializer(StrictSerializer):
    name = serializers.CharField(max_length=150)
    phone_number = PhoneField()
    whatsapp_number = PhoneField()


class RegistrationSerializer(ProfileUpdateSerializer):
    email = serializers.EmailField(max_length=254)

    def validate_email(self, value):
        return value.strip().lower()


class EmailRequestSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=254)

    def validate_email(self, value):
        return value.strip().lower()


class PasswordLoginSerializer(EmailRequestSerializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
    client = serializers.ChoiceField(choices=LoginCredential.Kind, default="web")


class RedeemSerializer(StrictSerializer):
    challenge_id = serializers.UUIDField()
    purpose = serializers.ChoiceField(
        choices=EmailChallenge.Purpose,
        required=False,
        help_text="Optional for code entry; resolved by the server after validating proof.",
    )
    code = serializers.RegexField(r"^[0-9]{6}$", required=False, write_only=True)
    token = serializers.CharField(max_length=128, required=False, write_only=True)
    client = serializers.ChoiceField(choices=LoginCredential.Kind, default="web")
    confirm_reactivation = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if ("code" in attrs) == ("token" in attrs):
            raise serializers.ValidationError("Supply exactly one code or link token.")
        return attrs


class PasswordSetupSerializer(StrictSerializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
    current_password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True, required=False
    )


class ConfirmationSerializer(StrictSerializer):
    confirm = serializers.BooleanField()

    def validate_confirm(self, value):
        if not value:
            raise serializers.ValidationError("Explicit confirmation is required.")
        return value


class EligibilitySerializer(serializers.Serializer):
    eligible = serializers.BooleanField()
    reasons = serializers.ListField(child=serializers.CharField())


class ProfileSerializer(serializers.ModelSerializer):
    has_password = serializers.SerializerMethodField()
    rental_eligibility = EligibilitySerializer(read_only=True)

    class Meta:
        model = Account
        fields = [
            "id",
            "name",
            "email",
            "email_verified",
            "phone_number",
            "whatsapp_number",
            "state",
            "has_password",
            "rental_eligibility",
        ]
        read_only_fields = fields

    def get_has_password(self, obj) -> bool:
        return obj.user.has_usable_password()


class PublicProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "name"]
        read_only_fields = fields


class LoginResponseSerializer(serializers.Serializer):
    account = ProfileSerializer()
    token = serializers.CharField(required=False, help_text="Mobile clients only; store securely.")
    csrf_token = serializers.CharField(required=False)


class MessageSerializer(serializers.Serializer):
    detail = serializers.CharField()


class ChallengeResponseSerializer(MessageSerializer):
    challenge_id = serializers.UUIDField()


class CsrfSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()

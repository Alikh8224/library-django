from django import forms
from django.conf import settings

class UploadForm(forms.Form):
    csv_file = forms.FileField(label="Кітапхана CSV файлы")

    def clean_csv_file(self):
        f = self.cleaned_data["csv_file"]
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("Тек .csv кеңейтімді файл қабылданады.")
        if f.size > settings.UPLOAD_MAX_BYTES:
            limit_mb = settings.UPLOAD_MAX_BYTES // (1024 * 1024)
            raise forms.ValidationError(f"Файл көлемі {limit_mb} МБ-тан аспауы тиіс.")
        return f
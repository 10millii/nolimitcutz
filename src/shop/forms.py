from django import forms
from django.db import transaction

from .models import Service, WeeklyHours

TIME_WIDGET = forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')


class HoursForm(forms.Form):
    """All seven weekdays on one form. A ticked day needs both times, closing after opening."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        existing = {h.weekday: h for h in WeeklyHours.objects.all()}
        for day, name in WeeklyHours.Weekday.choices:
            row = existing.get(day)
            self.fields[f'open_{day}'] = forms.BooleanField(required=False, initial=row is not None, label=name)
            self.fields[f'opens_{day}'] = forms.TimeField(
                required=False, widget=TIME_WIDGET, initial=row.opens_at if row else None, label=f'{name} opens',
            )
            self.fields[f'closes_{day}'] = forms.TimeField(
                required=False, widget=TIME_WIDGET, initial=row.closes_at if row else None, label=f'{name} closes',
            )

    def days(self):
        """Rows for the template: one per weekday, with its three fields and any error."""
        return [
            {
                'name': name,
                'open': self[f'open_{day}'],
                'opens': self[f'opens_{day}'],
                'closes': self[f'closes_{day}'],
                'errors': self.errors.get(f'closes_{day}', []) + self.errors.get(f'opens_{day}', []),
            }
            for day, name in WeeklyHours.Weekday.choices
        ]

    def clean(self):
        cleaned = super().clean()
        for day, name in WeeklyHours.Weekday.choices:
            if not cleaned.get(f'open_{day}'):
                continue
            opens, closes = cleaned.get(f'opens_{day}'), cleaned.get(f'closes_{day}')
            if opens is None or closes is None:
                self.add_error(f'closes_{day}', f'Set both an opening and a closing time for {name}, or untick it.')
            elif closes <= opens:
                self.add_error(f'closes_{day}', f'{name} closes before it opens. Check the times.')
        return cleaned

    @transaction.atomic
    def save(self):
        for day, _ in WeeklyHours.Weekday.choices:
            if self.cleaned_data[f'open_{day}']:
                WeeklyHours.objects.update_or_create(
                    weekday=day,
                    defaults={
                        'opens_at': self.cleaned_data[f'opens_{day}'],
                        'closes_at': self.cleaned_data[f'closes_{day}'],
                    },
                )
            else:
                WeeklyHours.objects.filter(weekday=day).delete()


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['name', 'duration_minutes', 'price']
        labels = {'duration_minutes': 'Length', 'price': 'Price'}
        widgets = {
            'duration_minutes': forms.NumberInput(attrs={'min': 15, 'max': 480, 'step': 15}),
            'price': forms.NumberInput(attrs={'min': 0, 'step': '0.01'}),
        }
        error_messages = {
            'name': {'required': 'Give it a name, like Cut.'},
            'duration_minutes': {'required': 'Enter the length in minutes, like 30.'},
            'price': {'required': 'Enter a price, like 30. Enter 0 if it\'s free.'},
        }

    def clean_duration_minutes(self):
        minutes = self.cleaned_data['duration_minutes']
        if not 15 <= minutes <= 480:
            raise forms.ValidationError('A service is between 15 minutes and 8 hours long.')
        # Matches the 15 minute slot step (PRD §8.13) so a service always ends on the grid. D08, Oct 26.
        if minutes % 15:
            raise forms.ValidationError('Use 15 minute steps, like 30, 45 or 60.')
        return minutes

    def clean_price(self):
        price = self.cleaned_data['price']
        if price < 0:
            raise forms.ValidationError('The price can\'t be negative.')
        return price

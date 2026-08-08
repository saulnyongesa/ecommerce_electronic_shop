from django import forms

CHECKBOX_WIDGETS = (forms.CheckboxInput,)
SELECT_WIDGETS = (forms.Select, forms.SelectMultiple)
FILE_WIDGETS = (forms.ClearableFileInput, forms.FileInput)


class BootstrapFormMixin:
    """Applies Bootstrap 5 form-control/form-select/form-check-input
    classes to every field's widget automatically, so individual forms
    don't need to repeat widget=forms.TextInput(attrs={'class': ...})
    boilerplate on every field.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            existing = widget.attrs.get('class', '')

            if isinstance(widget, CHECKBOX_WIDGETS):
                css_class = 'form-check-input'
            elif isinstance(widget, SELECT_WIDGETS):
                css_class = 'form-select'
            elif isinstance(widget, FILE_WIDGETS):
                css_class = 'form-control'
            else:
                css_class = 'form-control'

            widget.attrs['class'] = f'{existing} {css_class}'.strip()


class BootstrapForm(BootstrapFormMixin, forms.Form):
    pass


class BootstrapModelForm(BootstrapFormMixin, forms.ModelForm):
    pass

from django import forms

from apps.core.forms import BootstrapForm


class _SampleForm(BootstrapForm):
    name = forms.CharField()
    is_active = forms.BooleanField(required=False)
    category = forms.ChoiceField(choices=[('a', 'A'), ('b', 'B')])
    photo = forms.FileField(required=False)


def test_text_field_gets_form_control_class():
    form = _SampleForm()
    assert 'form-control' in form.fields['name'].widget.attrs['class']


def test_checkbox_field_gets_form_check_input_class():
    form = _SampleForm()
    assert 'form-check-input' in form.fields['is_active'].widget.attrs['class']


def test_select_field_gets_form_select_class():
    form = _SampleForm()
    assert 'form-select' in form.fields['category'].widget.attrs['class']


def test_file_field_gets_form_control_class():
    form = _SampleForm()
    assert 'form-control' in form.fields['photo'].widget.attrs['class']


def test_existing_widget_classes_are_preserved():
    class WidgetForm(BootstrapForm):
        name = forms.CharField(widget=forms.TextInput(attrs={'class': 'custom-class'}))

    form = WidgetForm()
    classes = form.fields['name'].widget.attrs['class'].split()
    assert 'custom-class' in classes
    assert 'form-control' in classes

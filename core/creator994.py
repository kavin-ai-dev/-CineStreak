"""Public, read-only product credits; deliberately independent of user accounts."""
from django.contrib.staticfiles import finders
from django.shortcuts import render
from django.views.decorators.http import require_safe

PORTRAIT = 'core/creator/portrait.jpg'
VIDEO = 'core/creator/intro.mp4'


@require_safe
def about_creator(request):
    portrait = PORTRAIT if finders.find(PORTRAIT) else None
    return render(request, 'core/creator994.html', {
        'creator_name': 'Kavin Prasanna S S',
        'creator_portrait': portrait,
        'creator_video': VIDEO if portrait and finders.find(VIDEO) else None,
    })

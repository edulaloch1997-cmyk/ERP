from django.urls import path
from . import views

app_name = 'quality'
urlpatterns = [
    # Quality lot records
    path('records/',               views.LotQualityRecordListView.as_view(),   name='record-list'),
    path('records/new/',           views.LotQualityRecordCreateView.as_view(), name='record-create'),
    path('records/<int:pk>/',      views.qualityrecord_detail,                 name='record-detail'),
    path('records/<int:pk>/edit/', views.LotQualityRecordUpdateView.as_view(), name='record-update'),
    # HACCP
    path('haccp/',                 views.HACCPProcessListView.as_view(),   name='haccp_list'),
    path('haccp/new/',             views.HACCPProcessCreateView.as_view(), name='haccp_create'),
    path('haccp/<int:pk>/',        views.haccp_process_detail,             name='haccp_detail'),
    path('haccp/<int:pk>/edit/',   views.HACCPProcessUpdateView.as_view(), name='haccp_update'),
    path('haccp/records/',         views.HACCPRecordListView.as_view(),    name='haccp_records'),
    path('haccp/records/new/',     views.haccp_record_create,              name='haccp_record_create'),
    # Quality forms (monthly sheets)
    path('forms/',                          views.QualityFormTypeListView.as_view(), name='form_list'),
    path('forms/<int:form_type_pk>/fill/',  views.quality_form_fill,               name='form_fill'),
    path('forms/<int:form_type_pk>/records/', views.quality_form_records,           name='form_records'),
    path('forms/records/<int:record_pk>/validate/', views.quality_form_validate,   name='form_validate'),
    path('forms/pending/',                  views.PendingValidationView.as_view(),  name='pending_validation'),
]

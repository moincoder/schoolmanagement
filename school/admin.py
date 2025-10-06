from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from . models import (
    Teacher, Course, Student, Classroom, Attendance, Guardian, 
    Exam, Result, Fee, UserProfile, Role, Permission, UserRole
)

# Unregister the default User admin
admin.site.unregister(User)

# User Management Admin
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'

class CustomUserAdmin(UserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_role', 'is_active', 'date_joined')
    list_select_related = ('profile',)
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'profile__role', 'profile__status')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    
    def get_role(self, obj):
        if hasattr(obj, 'profile') and obj.profile:
            return obj.profile.get_role_display()
        return 'No Profile'
    get_role.short_description = 'Role'
    get_role.admin_order_field = 'profile__role'

    def get_inline_instances(self, request, obj=None):
        if not obj:
            return list()
        return super(CustomUserAdmin, self).get_inline_instances(request, obj)

admin.site.register(User, CustomUserAdmin)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'status', 'department', 'employee_id', 'created_at']
    list_filter = ['role', 'status', 'department']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'employee_id']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'description', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'description']
    filter_horizontal = ['permissions']

@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ['name', 'codename', 'module']
    list_filter = ['module']
    search_fields = ['name', 'codename', 'description']

@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'assigned_date', 'assigned_by']
    list_filter = ['role', 'assigned_date']
    search_fields = ['user__username', 'role__name']

# Register your models here.
admin.site.register(Classroom)
admin.site.register(Guardian)

class AttendanceAdmin(admin.ModelAdmin):
    list_display=['student','course','date','status']
    search_fields=['student__first_name','student__last_name','course__title']
    list_filter=['status','course','date']
    date_hierarchy = 'date'
admin.site.register(Attendance, AttendanceAdmin)

admin.site.site_header="School Management Admin"
admin.site.site_title="School Management Admin Portal"
admin.site.index_title="Welcome to School Management Portal"   

class StudentAdmin(admin.ModelAdmin):
    list_display=['first_name','last_name','roll_no','email', 'get_user_account']
    search_fields=['first_name','last_name','roll_no','email']
    list_filter=['gender','course']
    
    def get_user_account(self, obj):
        if obj.user:
            return f"✓ {obj.user.username}"
        return "No Account"
    get_user_account.short_description = 'User Account'
admin.site.register(Student, StudentAdmin)

class TeacherAdmin(admin.ModelAdmin):
    list_display=['first_name','last_name','email','department', 'get_user_account']
    search_fields=['first_name','last_name','email','department']
    list_filter=['department']
    
    def get_user_account(self, obj):
        if obj.user:
            return f"✓ {obj.user.username}"
        return "No Account"
    get_user_account.short_description = 'User Account'
admin.site.register(Teacher, TeacherAdmin)

class CourseAdmin(admin.ModelAdmin):
    list_display=['title','code','teacher']
    search_fields=['title','code','teacher__first_name','teacher__last_name']
    list_filter=['teacher']
admin.site.register(Course, CourseAdmin)

class ExamAdmin(admin.ModelAdmin):
    list_display=['name','Course','date']
    search_fields=['name','Course__title']
    list_filter=['Course']
admin.site.register(Exam, ExamAdmin)

class ResultAdmin(admin.ModelAdmin):
    list_display=['student','exam','marks_obtained','total_marks']
    search_fields=['student__first_name','student__last_name','exam__name']
    list_filter=['exam']    
admin.site.register(Result, ResultAdmin)

class FeeAdmin(admin.ModelAdmin):
    list_display=['student','amount','due_date','status','payment_status']
    search_fields=['student__first_name','student__last_name','amount']
    list_filter=['status','due_date']
    
    def payment_status(self, obj):
        import datetime
        if obj.status == 'paid':
            return "Paid"
        elif obj.due_date < datetime.date.today():
            return "Overdue"
        else:
            return "Pending"    
    payment_status.short_description = 'Payment Status'
    payment_status.admin_order_field = 'due_date'

admin.site.register(Fee, FeeAdmin)

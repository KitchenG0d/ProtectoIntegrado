# Create your views here.
from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.forms import UserCreationForm
from django.forms import formset_factory
from django.db.models import Q
from .models import *
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.models import User
from django.forms import modelformset_factory,inlineformset_factory
from django.db.models import OuterRef, Exists
import json
from django.template import TemplateDoesNotExist
from django.db.models import Prefetch
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.core.mail import EmailMessage
from reportlab.pdfgen import canvas
from io import BytesIO
from decimal import Decimal
from .utils.pdf_generator import generar_pdf_cotizacion
import time


from .models import (
    Perfil
)

from .forms import (
    UsuarioForm,EditarUsuarioForm,CambiarPasswordForm,TrabajoForm,CotizacionForm
)

from .utils.moneda import obtener_tasa

# Vistas de autenticación
def login_view(request):
    logout(request)
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
    
    return render(request, 'pag/login.html')

#Para verificar roles de usuario
def es_administrador(user):
    # Los superusuarios siempre son considerados administradores
    if user.is_superuser:
        return True
    
    try:
        return user.perfil.rol == Perfil.ADMIN
    except Perfil.DoesNotExist:
        return False

def es_cotizador(user):
    try:
        return user.perfil.rol == Perfil.COTIZADOR
    except Perfil.DoesNotExist:
        return False

def es_asistente(user):
    try:
        return user.perfil.rol == Perfil.ASISTENTE
    except Perfil.DoesNotExist:
        return False

@login_required
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def dashboard(request):
    total_clientes = Cotizacion.objects.values('rut').distinct().count()
    context = {'clientes_unicos': total_clientes} 
    
    if es_administrador(request.user):
        return render(request, 'pag/dashboard_admin.html', context)
    elif es_cotizador(request.user):
        return render(request, 'pag/dashboard_cotizador.html', context)
    elif es_asistente(request.user):
        return render(request, 'pag/dashboard_asistente.html', context)
    else:
        messages.error(request, 'No tiene un rol asignado en el sistema')
        return redirect('logout')

@login_required
def listar_usuarios(request):
    if not es_administrador(request.user):
        messages.error(request, 'No tiene permisos para ver usuarios')
        return redirect('dashboard')
    
    usuarios = Perfil.objects.all().select_related('usuario')
    return render(request, 'pag/usuarios/listar_usuarios.html', {'usuarios': usuarios})

@login_required
def crear_usuario(request):
    if not es_administrador(request.user):
        messages.error(request, 'No tiene permisos para crear usuarios')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Usuario creado exitosamente')
            return redirect('listar_usuarios')
    else:
        form = UsuarioForm()
    
    return render(request, 'pag/usuarios/crear_usuario.html', {'form': form})

@login_required
def editar_usuario(request, pk):
    perfil = get_object_or_404(Perfil, pk=pk)
    usuario = perfil.usuario
    
    if request.method == 'POST':
        form = EditarUsuarioForm(request.POST, instance=usuario, perfil=perfil)
        
        if form.is_valid():
            try:
                usuario_actualizado = form.save()
                
                messages.success(
                    request, 
                    f'El usuario "{usuario_actualizado.username}" ha sido actualizado correctamente.'
                )
                return redirect('listar_usuarios')
            except Exception as e:
                messages.error(
                    request, 
                    f'Error al actualizar el usuario: {str(e)}'
                )
        else:
            messages.error(
                request, 
                'Por favor, corrija los errores en el formulario.'
            )
    else:
        form = EditarUsuarioForm(instance=usuario, perfil=perfil)
    
    context = {
        'form': form,
        'perfil': perfil,
        'usuario': usuario,
        'titulo': f'Editar Usuario: {usuario.username}',
        'accion': 'Actualizar'
    }
    
    return render(request, 'pag/usuarios/editar_usuario.html', context)

@login_required
def eliminar_usuario(request, pk):
    perfil = get_object_or_404(Perfil, pk=pk)
    usuario = perfil.usuario
    
    # Evitar que el usuario se elimine a sí mismo
    if usuario == request.user:
        mensaje_error = 'No puedes eliminar tu propia cuenta.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': mensaje_error
            })
        else:
            messages.error(request, mensaje_error)
            return redirect('listar_usuarios')
    
    if request.method == 'POST':
        usuario_username = usuario.username
        
        try:
            # Verificar si es el último administrador
            if perfil.rol == 'administrador':
                admin_count = Perfil.objects.filter(rol='administrador').count()
                if admin_count <= 1:
                    mensaje_error = 'No se puede eliminar el último administrador del sistema.'
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': mensaje_error
                        })
                    else:
                        messages.error(request, mensaje_error)
                        return redirect('listar_usuarios')
            
            # Eliminar el usuario (esto también eliminará el perfil por CASCADE)
            usuario.delete()
            
            mensaje_exito = f'El usuario "{usuario_username}" ha sido eliminado correctamente.'
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': mensaje_exito
                })
            else:
                messages.success(request, mensaje_exito)
                return redirect('listar_usuarios')
                
        except Exception as e:
            mensaje_error = f'Error al eliminar el usuario: {str(e)}'
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': mensaje_error
                })
            else:
                messages.error(request, mensaje_error)
                return redirect('listar_usuarios')
    
    # Si es GET, redirigir a la lista
    return redirect('listar_usuarios')

@login_required
def cambiar_password_usuario(request, pk):
    perfil = get_object_or_404(Perfil, pk=pk)
    usuario = perfil.usuario
    
    if request.method == 'POST':
        form = CambiarPasswordForm(request.POST)
        
        if form.is_valid():
            try:
                nueva_password = form.cleaned_data['password1']
                
                # Establecer la contraseña SIN validaciones de Django
                usuario.set_password(nueva_password)
                usuario.save()
                
                # Si es el usuario actual, actualizar la sesión
                if usuario == request.user:
                    update_session_auth_hash(request, usuario)
                    messages.success(
                        request, 
                        'Tu contraseña ha sido cambiada correctamente y tu sesión se mantiene activa.'
                    )
                else:
                    messages.success(
                        request, 
                        f'La contraseña del usuario "{usuario.username}" ha sido cambiada correctamente.'
                    )
                
                return redirect('listar_usuarios')
                
            except Exception as e:
                messages.error(
                    request, 
                    f'Error al cambiar la contraseña: {str(e)}'
                )
        else:
            messages.error(
                request, 
                'Por favor, corrija los errores en el formulario.'
            )
    else:
        form = CambiarPasswordForm()
    
    context = {
        'form': form,
        'perfil': perfil,
        'usuario': usuario,
        'titulo': f'Cambiar Contraseña: {usuario.username}',
        'es_propio_usuario': usuario == request.user
    }
    
    return render(request, 'pag/usuarios/cambiar_password.html', context)

@login_required
def crear_trabajo(request):
    if not es_cotizador(request.user):
        messages.error(request, 'No tiene permisos para agregar trabajos')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = TrabajoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Trabajo agregado exitosamente')
            return redirect('listar_trabajos')
    else:
        form = TrabajoForm()
    
    return render(request, 'pag/trabajos/crear_trabajo.html', {'form': form})

@login_required
def listar_trabajos(request):
    if not es_cotizador(request.user) and not es_asistente(request.user):
        messages.error(request, 'No tiene permisos para ver trabajos')
        return redirect('dashboard')
    
    trabajos_queryset = Trabajos.objects.all().order_by('nombre')  # ordena por nombre
    paginator = Paginator(trabajos_queryset, 10)  # 10 trabajos por página
    page_number = request.GET.get('page')
    trabajos = paginator.get_page(page_number)

    return render(request, 'pag/trabajos/listar_trabajos.html', {
        'trabajos': trabajos
    })

@login_required
def eliminar_trabajo(request, pk):
    trabajo = get_object_or_404(Trabajos, pk=pk)
    try:
        trabajo.delete()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': 'Trabajo eliminado correctamente'})
        else:
            messages.success(request, 'Trabajo eliminado correctamente')
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})
        else:
            messages.error(request, f'Error al eliminar el trabajo: {str(e)}')
    return redirect('listar_trabajos')

@login_required
def editar_trabajo(request, pk):
    trabajo = get_object_or_404(Trabajos, pk=pk)
    if request.method == 'POST':
        form = TrabajoForm(request.POST, instance=trabajo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Trabajo actualizado correctamente.')
            return redirect('listar_trabajos')
        else:
            messages.error(request, 'Por favor, corrija los errores en el formulario.')
    else:
        form = TrabajoForm(instance=trabajo)
    context = {
        'form': form,
        'trabajo': trabajo,
        'titulo': f'Editar Trabajo: {trabajo.nombre}',
        'accion': 'Actualizar'
    }
    return render(request, 'pag/trabajos/editar_trabajo.html', context)

@login_required


def crear_cotizacion(request):
    if request.method == 'POST':
        form = CotizacionForm(request.POST)
        moneda = request.POST.get('moneda')  # CLP, USD, EUR
        if form.is_valid() and moneda:
            cotizacion = form.save(commit=False)
            cotizacion.moneda = moneda
            cotizacion.save()
            form.save_m2m()

            trabajos = form.cleaned_data.get('trabajos', [])
            monto_clp = Decimal("0")
            iva_total = Decimal("0")
            impuesto_total = Decimal("0")

            for t in trabajos:
                ct = CotizacionTrabajo.objects.create(
                    cotizacion=cotizacion,
                    trabajo=t,
                    nombre_trabajo=t.nombre,
                    precio_trabajo=t.precio
                )
                monto_clp += Decimal(t.precio)

                # IVA e impuesto por trabajo
                iva_total += Decimal(t.precio) * Decimal("0.19")
                if t.impuesto_adicional:  # campo agregado en tu modelo
                    impuesto_total += Decimal(t.precio) * (Decimal(t.impuesto_adicional) / Decimal("100"))

            # Conversión de moneda
            tasa = Decimal(str(obtener_tasa(moneda)))
            monto_base = monto_clp * tasa
            iva_convertido = iva_total * tasa
            impuesto_convertido = impuesto_total * tasa
            monto_total = monto_base + iva_convertido + impuesto_convertido

            # Guardar en cotización
            cotizacion.monto_total = monto_total
            cotizacion.save()

            # Formato según moneda
            simbolo = "$"
            if moneda == "USD":
                simbolo = "US$"
            elif moneda == "EUR":
                simbolo = "€"

            monto_str = f"{simbolo}{monto_base:.2f}"
            iva_str = f"{simbolo}{iva_convertido:.2f}"
            impuesto_str = f"{simbolo}{impuesto_convertido:.2f}"
            total_str = f"{simbolo}{monto_total:.2f}"

            # Generar PDF
            buffer = generar_pdf_cotizacion(cotizacion, monto_str, iva_str, impuesto_str, total_str, moneda)

            buffer.seek(0)

            # Guardar PDF en el modelo
            from django.core.files.base import ContentFile
            cotizacion.pdf.save(
                f'cotizacion_{cotizacion.id}.pdf',
                ContentFile(buffer.getvalue())
            )

            
            # Enviar correo con PDF adjunto
            MAX_REINTENTOS = 5
            ESPERA_SEGUNDOS = 10

            try:
                asunto = "Cotización creada"
                cuerpo = (
                    f"Estimado/a {cotizacion.nombre},\n\n"
                    f"Adjunto encontrará el PDF de su cotización.\n\n"
                    "Gracias por preferirnos."
                )
                email = EmailMessage(
                    asunto,
                    cuerpo,
                    None,  # Usa DEFAULT_FROM_EMAIL
                    [cotizacion.mail],
                )
                email.attach('cotizacion.pdf', buffer.read(), 'application/pdf')

                enviado = False
                for intento in range(MAX_REINTENTOS):
                    try:
                        email.send(fail_silently=False)
                        enviado = True
                        break  # si se envió, sal del bucle
                    except Exception as e:
                        if intento < MAX_REINTENTOS - 1:
                            time.sleep(ESPERA_SEGUNDOS)  # esperar antes de reintentar
                        else:
                            raise e  # último intento, relanzamos el error

                if enviado:
                    messages.success(request, "Correo enviado con éxito.")
                else:
                    messages.error(request, "No se pudo enviar el correo después de varios intentos.")

            except Exception as e:
                messages.error(request, f"Error al enviar el correo: {str(e)}")
            return redirect('listar_cotizacion')
    else:
        form = CotizacionForm()
    return render(request, 'pag/cotizacion/crear_cotizacion.html', {'form': form})

@login_required
def listar_cotizacion(request):
    if not es_cotizador(request.user) and not es_asistente(request.user):
        messages.error(request, 'No tiene permisos para ver cotizaciones')
        return redirect('dashboard')

    # Ordenar de la más antigua a la más nueva
    cotizaciones_queryset = Cotizacion.objects.prefetch_related('trabajos').order_by('id')
    
    paginator = Paginator(cotizaciones_queryset, 5)  # 10 por página
    page = request.GET.get('page')
    cotizaciones = paginator.get_page(page)

    return render(request, 'pag/cotizacion/listar_cotizacion.html', {
        'cotizaciones': cotizaciones,
        'total_cotizaciones': cotizaciones_queryset.count()
    })

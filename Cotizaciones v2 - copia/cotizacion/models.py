from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from decimal import Decimal

# Create your models here.

def validar_run(run):
    run = run.upper().replace(".", "").replace("-", "")
    if not run[:-1].isdigit():
        raise ValidationError("El RUN debe tener una parte numérica válida.")
    
    cuerpo = run[:-1]
    dv = run[-1]

    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1

    resto = suma % 11
    verificador = 11 - resto

    if verificador == 11:
        dv_esperado = '0'
    elif verificador == 10:
        dv_esperado = 'K'
    else:
        dv_esperado = str(verificador)

    if dv != dv_esperado:
        raise ValidationError("El RUN ingresado no es válido.")

class Perfil(models.Model):
    ADMIN = 'administrador'
    COTIZADOR = 'cotizador'
    ASISTENTE = 'asistente'

    ROLES = [
        (ADMIN, 'Administrador'),
        (COTIZADOR, 'Cotizador'),
        (ASISTENTE, 'Asistente'),
    ]

    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    rol = models.CharField(max_length=20, choices=ROLES)
    run = models.CharField(max_length=12, unique=True, validators=[validar_run])  # Nuevo campo con validación

    def __str__(self):
        return f"{self.usuario.username} - {self.get_rol_display()}"

    def clean(self):
        super().clean()
        if self.rol == self.JEFE_BODEGA:
            if Perfil.objects.filter(usuario=self.usuario, rol=self.BODEGUERO).exists():
                raise ValidationError("Un usuario no puede ser Jefe de Bodega y Bodeguero al mismo tiempo.")
        elif self.rol == self.BODEGUERO:
            if Perfil.objects.filter(usuario=self.usuario, rol=self.JEFE_BODEGA).exists():
                raise ValidationError("Un usuario no puede ser Bodeguero y Jefe de Bodega al mismo tiempo.")

from django.db import models

class Trabajos(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    precio = models.PositiveIntegerField()
    impuesto_adicional = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        help_text="Impuesto adicional en porcentaje"
    )
    
    def __str__(self):
        return self.nombre

    def precio_con_impuesto(self):
        return self.precio + (self.precio * self.impuesto_adicional / 100)

class Cotizacion(models.Model):
    MONEDAS = [
        ('CLP', 'CLP'),
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('GBP', 'GBP'),
    ]

    rut = models.CharField(max_length=12, validators=[validar_run])
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)
    ciudad = models.CharField(max_length=100)
    mail = models.EmailField()
    trabajos = models.ManyToManyField(Trabajos)
    monto_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # 👈 aquí
    moneda = models.CharField(max_length=3, choices=MONEDAS, default='CLP')
    pdf = models.FileField(upload_to='cotizaciones/', blank=True, null=True)  # <-- nuevo
    

    def __str__(self):
        return f"Cotización de {self.nombre} ({self.rut})"
    
    @property
    def monto_formateado(self):
        """
        Devuelve el monto total con formato según la moneda
        """
        if self.moneda == 'CLP':
            # Enteros con separador de miles
            return f"{int(self.monto_total):,} {self.moneda}"
        else:
            # Decimales con 2 cifras
            return f"{self.monto_total:.2f} {self.moneda}"

class CotizacionTrabajo(models.Model):
    trabajo = models.ForeignKey(Trabajos, on_delete=models.SET_NULL, null=True, blank=True)
    nombre_trabajo = models.CharField(max_length=200)
    precio_trabajo = models.DecimalField(max_digits=10, decimal_places=2)
    cotizacion = models.ForeignKey(Cotizacion, on_delete=models.CASCADE)

    def save(self, *args, **kwargs):
        if self.trabajo:
            self.nombre_trabajo = self.trabajo.nombre
            self.precio_trabajo = self.trabajo.precio
        super().save(*args, **kwargs)


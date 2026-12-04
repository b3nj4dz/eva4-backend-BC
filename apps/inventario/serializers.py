from rest_framework import serializers

from .models import CategoriaEquipo, EquipoInformatico


class CategoriaEquipoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaEquipo
        fields = ('id', 'nombre', 'slug', 'descripcion', 'activo')
        read_only_fields = ('id', 'slug')


class EquipoInformaticoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipoInformatico
        fields = '__all__'
        read_only_fields = ('id', 'fecha_creacion', 'fecha_actualizacion')

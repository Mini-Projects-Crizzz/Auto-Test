class SaldoInsuficienteError(Exception):
    pass

class CuentaBancaria:
    def __init__(self, titular: str, saldo_inicial: float = 0.0):
        self.titular = titular
        self.saldo = saldo_inicial
        self.activa = True

    def depositar(self, cantidad: float):
        if not self.activa:
            raise ValueError("Operación denegada: La cuenta está inactiva")
        if cantidad <= 0:
            raise ValueError("La cantidad a depositar debe ser positiva")
        
        self.saldo += cantidad
        return self.saldo

    def retirar(self, cantidad: float):
        if not self.activa:
            raise ValueError("Operación denegada: La cuenta está inactiva")
        if cantidad > self.saldo:
            raise SaldoInsuficienteError(f"Fondos insuficientes. Saldo actual: {self.saldo}")
        
        self.saldo -= cantidad
        return self.saldo

    def desactivar_cuenta(self):
        self.activa = False
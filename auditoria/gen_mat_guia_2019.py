"""Genera staging/mat_guia_2019.json: preguntas de Matematicas Financieras basadas en la guia AMV
(5.MATEMATICAS_FINANCIERAS_2019 + guia de ejercicios 2020). Todas las cifras se calculan aqui."""
import json
import sys

OUT = sys.argv[1]


def pesos(x, dec=0):
    s = f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-$" + s[1:]) if s.startswith("-") else "$" + s


def pct(x, dec=2):
    return f"{x * 100:.{dec}f}".replace(".", ",") + "%"


def num(x, dec=4):
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def vp_anual(a, i, n):
    return a * (1 - (1 + i) ** -n) / i


def vf_anual(a, i, n):
    return a * ((1 + i) ** n - 1) / i


def vpn(i, flujos):
    return sum(f / (1 + i) ** k for k, f in enumerate(flujos))


def tir(flujos, lo=-0.99, hi=10.0):
    for _ in range(200):
        mid = (lo + hi) / 2
        if vpn(mid, flujos) > 0:
            lo = mid
        else:
            hi = mid
    return mid


Q = []


def add(pregunta, opciones, respuesta, explicacion):
    assert len(set(opciones)) == 4, opciones
    Q.append({
        "id": f"MAT-G{len(Q) + 1:02d}",
        "materia": "MatematicasFinancieras",
        "pregunta": pregunta,
        "opciones": dict(zip("ABCD", opciones)),
        "respuesta": respuesta,
        "explicacion": explicacion,
    })


# ---------------------------------------------------------------- conceptos VPN / TIR
add("Segun la guia AMV de Matematicas Financieras, el Valor Presente Neto (VPN) de un proyecto es:",
    ["La suma aritmetica de todos los flujos de caja del proyecto, sin descontar",
     "El valor presente, en el momento cero, de todos los flujos de caja, incluido el inicial, descontados a la tasa minima requerida de retorno",
     "La tasa de interes que hace que los ingresos igualen a los egresos del proyecto",
     "El valor futuro de los flujos de caja positivos reinvertidos a la tasa de oportunidad"],
    "B",
    "El VPN es el valor presente en el momento cero de todos los flujos de caja, incluido el inicial, descontados a la tasa minima requerida de retorno (tasa de interes de oportunidad). La opcion C describe la TIR.")

add("Un proyecto evaluado a la tasa minima requerida por el inversionista arroja un VPN exactamente igual a cero. Segun la guia AMV, que se concluye?",
    ["El proyecto se rechaza porque no genera ninguna rentabilidad",
     "El proyecto se acepta, pues renta exactamente la tasa exigida",
     "El proyecto pierde dinero equivalente a la inversion inicial",
     "No se puede concluir nada sin calcular el valor futuro del proyecto"],
    "B",
    "Si el VPN es igual a cero o positivo, el proyecto se acepta: con VPN = 0 renta exactamente la tasa exigida y con VPN > 0 renta mas de lo exigido. Un VPN de cero no significa rentabilidad nula sino rentabilidad igual a la tasa de descuento usada.")

add("Un proyecto tiene un VPN negativo calculado a la tasa de oportunidad del inversionista. Cual es la interpretacion correcta?",
    ["El proyecto renta por debajo de la tasa minima exigida y debe rechazarse",
     "El proyecto tiene una TIR negativa necesariamente",
     "El proyecto genera perdidas contables en todos sus periodos",
     "El proyecto debe aceptarse si su TIR es positiva"],
    "A",
    "Un VPN negativo indica que el proyecto renta por debajo de la tasa minima exigida (destruye valor) y se rechaza. No implica que la TIR sea negativa: puede ser positiva pero menor que la tasa exigida, como el bono del ejemplo 3 de la guia (TIR 6,25% frente a 9% exigido).")

add("En la guia AMV, el VP de un proyecto (el valor presente de los flujos futuros SIN restar la inversion inicial) resulta en $63.404.471 a una tasa del 9% E.A. Que significa esa cifra?",
    ["Es la ganancia neta del proyecto en pesos de hoy",
     "Es el valor maximo que podria invertirse hoy en el proyecto y aun asi obtener el 9% E.A. requerido",
     "Es el valor futuro del proyecto al final de su vida util",
     "Es la inversion minima necesaria para que la TIR supere el 9% E.A."],
    "B",
    "El VP (sin restar el flujo inicial) indica cuanto podria pagarse como maximo hoy por los flujos futuros y aun asi obtener la tasa requerida. En el ejemplo de la guia, podria invertirse hasta $63.404.471 en la alternativa y aun asi obtener el 9% E.A. La ganancia neta en pesos de hoy es el VPN, no el VP.")

add("La Tasa Interna de Retorno (TIR) de un proyecto se define como:",
    ["La tasa minima que el inversionista exige a sus inversiones",
     "La tasa de interes que hace que el VPN del proyecto sea igual a cero",
     "El promedio aritmetico de las rentabilidades anuales del proyecto",
     "La tasa de reinversion efectiva de los flujos positivos del proyecto"],
    "B",
    "La TIR es la tasa de interes que hace igual a cero el VPN, es decir, la que iguala los ingresos y los egresos del proyecto en un mismo punto del tiempo. La tasa minima exigida (opcion A) es la tasa de oportunidad con la que se compara la TIR.")

add("Que supuesto implicito tiene la TIR, segun la guia AMV de Matematicas Financieras?",
    ["Que los flujos de caja positivos se reinvierten a la tasa libre de riesgo",
     "Que los flujos de caja se reinvierten a la misma TIR durante toda la vida del proyecto",
     "Que todos los flujos de caja del proyecto son iguales",
     "Que la inflacion es igual a cero durante la vida del proyecto"],
    "B",
    "La TIR supone la reinversion de los flujos de caja a la misma tasa TIR durante toda la vida del proyecto, aunque esto es improbable. Cuando se conoce la tasa de reinversion de los flujos positivos, se calcula la TIR modificada o Rendimiento Compuesto al Vencimiento (RCV).")

add("La TIR calculada cuando se conoce la tasa a la que se reinvierten los flujos de caja positivos se conoce como:",
    ["TIR nominal",
     "TIR modificada o Rendimiento Compuesto al Vencimiento (RCV)",
     "Tasa de oportunidad",
     "Valor presente neto ajustado"],
    "B",
    "Segun la guia, la TIR calculada cuando se conoce la tasa de reinversion de los flujos de caja positivos se conoce como TIR modificada o Rendimiento Compuesto al Vencimiento (RCV).")

add("Se calcula la TIR de un proyecto cuyos flujos de caja netos son MENSUALES y el resultado es 1,5%. Como debe interpretarse esa tasa?",
    ["Como 1,5% efectivo anual",
     "Como 1,5% efectivo mensual, que equivale a cerca de 19,56% E.A.",
     "Como 1,5% nominal anual mes vencido",
     "Como 18% efectivo anual (1,5% x 12)"],
    "B",
    "La TIR resulta efectiva segun la periodicidad del flujo de caja. Con flujos mensuales, la TIR es una tasa efectiva mensual: (1+0,015)^12 - 1 = 19,56% E.A. Multiplicar por 12 (opcion D) da la tasa nominal anual mes vencido (18% N.A.M.V.), no la efectiva.")

add("Al ingresar un flujo de caja en la calculadora financiera para hallar el VPN o la TIR, en uno de los periodos intermedios el proyecto no tiene flujo. Que recomienda la guia AMV?",
    ["Omitir ese periodo y continuar con el siguiente flujo",
     "Ingresar cero (0) en ese periodo; de lo contrario la herramienta no lo tendra en cuenta",
     "Repartir el flujo del periodo siguiente entre ambos periodos",
     "Ingresar el flujo del periodo anterior con signo negativo"],
    "B",
    "Cuando en alguno de los periodos no hay flujo de caja, se debe ingresar cero (0); de lo contrario la calculadora no tendra en cuenta dicho periodo y desplazara los flujos posteriores. La guia recomienda ademas trabajar con la menor periodicidad del flujo, netear los flujos de un mismo periodo y registrar ingresos y egresos con signos opuestos.")

add("Un proyecto tiene flujos mensuales y trimestrales, y en algunos meses hay tanto un ingreso como un egreso. Segun la guia AMV, como deben ingresarse a la calculadora para calcular la TIR?",
    ["Con periodicidad trimestral, sumando los flujos mensuales de cada trimestre",
     "Con periodicidad mensual, registrando en cada mes el flujo de caja neto (ingresos menos egresos)",
     "Con periodicidad anual, para obtener directamente la tasa E.A.",
     "Ingresando primero todos los ingresos y luego todos los egresos"],
    "B",
    "Debe trabajarse con la menor periodicidad del flujo de caja (mensual, si hay flujos mensuales y trimestrales) y, cuando en un mismo periodo hay varios flujos, calcular el flujo neto, pues la herramienta solo recibe un flujo por periodo.")

add("Un inversionista exige el 14% E.A. y un proyecto tiene una TIR de 12% E.A. Que decision corresponde, segun el criterio de la TIR?",
    ["Aceptarlo, porque la TIR es positiva",
     "Rechazarlo, porque la TIR es menor que la tasa minima requerida",
     "Aceptarlo, porque la diferencia es de solo 2 puntos porcentuales",
     "No se puede decidir sin conocer el VP del proyecto"],
    "B",
    "Si la TIR es igual o mayor que la tasa minima requerida de retorno, el proyecto se acepta; si es menor, se rechaza. Con TIR de 12% frente a 14% exigido, el proyecto se rechaza (ademas, su VPN al 14% seria negativo).")

# ---------------------------------------------------------------- calculos VPN / TIR
f = [-50e6, 15e6, 20e6, 25e6]
v12 = vpn(0.12, f)
add("Un proyecto requiere una inversion de $50.000.000 y genera flujos de $15.000.000, $20.000.000 y $25.000.000 al final de los anos 1, 2 y 3. Si el inversionista exige el 12% E.A., cual es el VPN y que se decide?",
    [f"VPN = {pesos(v12)}; se rechaza",
     f"VPN = {pesos(10e6)}; se acepta",
     f"VPN = {pesos(vpn(0.12, f) + 50e6)}; se acepta",
     f"VPN = {pesos(-v12)}; se acepta"],
    "A",
    f"VPN = -50.000.000 + 15.000.000/1,12 + 20.000.000/1,12^2 + 25.000.000/1,12^3 = {pesos(v12)}. Como es negativo, el proyecto renta menos del 12% exigido y se rechaza. $10.000.000 es la suma sin descontar y {pesos(v12 + 50e6)} es el VP sin restar la inversion.")

add("Un titulo se compra hoy por $80.000.000, no paga flujos intermedios y paga $106.480.000 al final del ano 3. Cual es su TIR?",
    ["10,00% E.A.", "11,10% E.A.", "33,10% E.A.", "9,52% E.A."],
    "A",
    "La TIR cumple 80.000.000 = 106.480.000/(1+i)^3, luego i = (106.480.000/80.000.000)^(1/3) - 1 = 1,331^(1/3) - 1 = 10,00% E.A. 11,10% es el rendimiento simple promedio (33,10%/3) y 33,10% es la rentabilidad acumulada en los 3 anos, no la tasa efectiva anual.")

f2 = [-30e6, 13e6, 13e6, 13e6]
v10 = vpn(0.10, f2)
v15 = vpn(0.15, f2)
add("Un proyecto cuesta $30.000.000 y genera $13.000.000 al final de cada uno de los proximos 3 anos. Su VPN es positivo al 10% E.A. y negativo al 15% E.A. Que se puede afirmar de su TIR?",
    ["Es menor que 10% E.A.",
     "Esta entre 10% y 15% E.A.",
     "Es mayor que 15% E.A.",
     "Es exactamente 12,5% E.A., el promedio de ambas tasas"],
    "B",
    f"VPN(10%) = {pesos(v10)} y VPN(15%) = {pesos(v15)}. Como el VPN cambia de signo entre ambas tasas, la TIR (tasa con VPN = 0) esta entre 10% y 15% E.A.; es el metodo de tanteo que describe la guia. Con la calculadora se obtiene TIR = {pct(tir(f2))} E.A., que no coincide con el promedio simple de las dos tasas.")

# ---------------------------------------------------------------- anualidades
add("Segun la guia AMV, cual de las siguientes NO es una caracteristica de una anualidad?",
    ["Todos los flujos son de igual valor",
     "Todos los pagos se hacen a iguales intervalos de tiempo",
     "Los pagos aumentan cada periodo en proporcion a la inflacion",
     "A todos los pagos se les aplica la misma tasa de interes"],
    "C",
    "Una anualidad es una serie uniforme de flujos: todos de igual valor, numero de pagos igual al numero de periodos, pagos a intervalos iguales y la misma tasa de interes para todos. Pagos que crecen con la inflacion no forman una serie uniforme.")

add("Una anualidad diferida se caracteriza porque:",
    ["Los pagos se hacen al inicio de cada periodo",
     "El primer pago se realiza despues de que transcurre cierto numero de periodos diferidos",
     "Los pagos cambian de valor despues del periodo de gracia",
     "La tasa de interes cambia en cada periodo"],
    "B",
    "La anualidad diferida es un conjunto de pagos iguales en intervalos iguales cuyo primer pago comienza despues de que transcurre cierto numero de periodos diferidos. Su valor presente es VP = A[(1-(1+i)^-n)/i](1+i)^-m, donde m es el numero de periodos diferidos.")

i = 0.015
vpd = vp_anual(500_000, i, 10) * (1 + i) ** -3
add("Se financia una compra con 10 cuotas mensuales iguales de $500.000, la primera de las cuales se paga al final del mes 4. Con una tasa del 1,5% mensual, cual es el valor de contado de la compra?",
    [pesos(vpd), pesos(vp_anual(500_000, i, 10)), pesos(vp_anual(500_000, i, 10) * (1 + i) ** -4), pesos(5_000_000)],
    "A",
    f"Es una anualidad diferida: la anualidad se lleva al mes 3 (un periodo antes del primer pago) y de alli al momento 0. VP = 500.000 x [(1-1,015^-10)/0,015] x 1,015^-3 = {pesos(vp_anual(500_000, i, 10))} x 1,015^-3 = {pesos(vpd)}. Descontar 4 periodos en lugar de 3 es el error tipico (da {pesos(vp_anual(500_000, i, 10) * (1 + i) ** -4)}).")

im = 1.18 ** (1 / 12) - 1
cuota = 20e6 * im / (1 - (1 + im) ** -36)
cuota_mal = 20e6 * 0.015 / (1 - 1.015 ** -36)
add("Un banco presta $20.000.000 a 36 cuotas mensuales iguales y vencidas, a una tasa del 18% E.A. Cual es el valor aproximado de la cuota?",
    [pesos(cuota), pesos(cuota_mal), pesos(20e6 / 36), pesos(20e6 * 1.18 ** 3 / 36)],
    "A",
    f"Primero se convierte la tasa a la periodicidad de los pagos: i = 1,18^(1/12) - 1 = {pct(im, 4)} mensual. Luego A = VP x i / (1-(1+i)^-n) = 20.000.000 x {pct(im, 4)} / (1-(1+{pct(im, 4)})^-36) = {pesos(cuota)}. Usar 18%/12 = 1,5% (tratar la E.A. como nominal) da {pesos(cuota_mal)}, que es incorrecto.")

a_aho = 30e6 * 0.01 / (1.01 ** 24 - 1)
add("Una persona quiere tener $30.000.000 dentro de 24 meses haciendo depositos mensuales iguales al final de cada mes en un fondo que reconoce el 1% mensual. Cuanto debe depositar cada mes?",
    [pesos(a_aho), pesos(30e6 / 24), pesos(30e6 * 0.01 / (1 - 1.01 ** -24)), pesos(30e6 / 1.01 ** 24 / 24)],
    "A",
    f"Es el valor futuro de una anualidad vencida despejando la cuota: A = VF x i / ((1+i)^n - 1) = 30.000.000 x 0,01 / (1,01^24 - 1) = {pesos(a_aho)}. La opcion con la formula (1-(1+i)^-n) usa el factor de valor presente, que corresponde a un credito de $30.000.000 hoy, no a una meta futura.")

isem = 1.10 ** 0.5 - 1
vfs = vf_anual(5e6, isem, 3)
add("Un ahorrador deposita $5.000.000 al final de cada semestre durante 3 semestres en una cuenta que paga el 10% E.A. Cual es su saldo al final del semestre 3?",
    [pesos(vfs), pesos(vf_anual(5e6, 0.05, 3)), pesos(15e6), pesos(vf_anual(5e6, 0.10, 3))],
    "A",
    f"La tasa se lleva a la periodicidad de los depositos: i = 1,10^(1/2) - 1 = {pct(isem, 4)} semestral. VF = 5.000.000 x ((1+i)^3 - 1)/i = {pesos(vfs)}. Usar 10%/2 = 5% semestral (tratar la E.A. como nominal) da {pesos(vf_anual(5e6, 0.05, 3))}.")

# ---------------------------------------------------------------- indicadores
add("Segun la guia AMV, el Indicador Basico de Referencia (IBR) se publica para los plazos de:",
    ["1 dia (overnight), 1 mes, 3 meses y 6 meses",
     "30, 60, 90 y 180 dias de CDT",
     "Unicamente 90 dias",
     "1, 3, 5 y 10 anos"],
    "A",
    "El IBR es una tasa de referencia de corto plazo, en pesos, con plazos de 1 dia, 1 mes, 3 meses y 6 meses; refleja el precio al que los bancos estan dispuestos a captar u ofrecer recursos en el mercado monetario. Los plazos de 1, 3 y 6 meses se basan en la cotizacion de swaps OIS. La referencia a CDT a 90 dias corresponde a la DTF.")

add("La DTF se calcula como:",
    ["El promedio simple de las tasas de colocacion de los bancos a un ano",
     "El promedio ponderado de las tasas de captacion de los CDT a 90 dias de bancos, corporaciones financieras y companias de financiamiento, con vigencia semanal",
     "La tasa de intervencion del Banco de la Republica mas un margen",
     "La mediana de las cotizaciones de swaps OIS a 3 meses"],
    "B",
    "La DTF es el promedio ponderado (por monto) de las tasas de interes de captacion que las entidades reconocen a los CDT a 90 dias; su vigencia es semanal y se expresa como nominal trimestre anticipado. La mediana de cotizaciones OIS describe el IBR.")

add("Segun la guia AMV, cual de las siguientes afirmaciones sobre la UVR es correcta?",
    ["La calcula el DANE y refleja la variacion de la tasa de cambio",
     "Refleja el poder adquisitivo de la moneda con base en la variacion del IPC del mes inmediatamente anterior; la definio la Ley 546 de 1999 y la certifica el Banco de la Republica",
     "Es una tasa nominal trimestre anticipado que se usa para CDT",
     "Se ajusta una vez al ano con la inflacion del ano anterior"],
    "B",
    "La UVR refleja el poder adquisitivo de la moneda con base en la variacion del IPC del mes inmediatamente anterior, se usa en creditos de vivienda (y en TES UVR), fue definida por la Ley 546 de 1999 y la certifica el Banco de la Republica. Su valor cambia diariamente, no una vez al ano.")

add("Por que la tasa de un titulo indexado a IPC + spread se calcula como (1+IPC)(1+spread) - 1 y no como IPC + spread?",
    ["Porque el IPC es una tasa nominal y el spread es anticipado",
     "Porque ambas son tasas efectivas y dos tasas efectivas no se pueden sumar o restar directamente",
     "Porque la Superintendencia Financiera prohibe sumar tasas",
     "Porque el spread siempre se expresa en unidades de UVR"],
    "B",
    "El IPC representa una tasa compuesta de las variaciones de los ultimos 12 meses (efectiva) y el spread tambien se expresa de forma efectiva; como dos tasas efectivas no se pueden sumar directamente, la tasa total es una tasa combinada: (1+IPC)(1+spread) - 1. En cambio, DTF + spread e IBR + spread si se suman porque ambos componentes son nominales.")

uvr = 380 * 1.004 ** (10 / 31)
add("La UVR del 15 de un mes es 380,0000. La variacion mensual del IPC del mes anterior fue 0,40% y el periodo de calculo tiene 31 dias. Cual es la UVR 10 dias despues de iniciado el periodo de calculo?",
    [num(uvr), num(380 * 1.004), num(380 * (1 + 0.004 * 10 / 30)), num(380 * 1.004 ** (31 / 10))],
    "A",
    f"Formula del Banco de la Republica: UVRt = UVR15 x (1+IPC)^(t/d) = 380 x 1,004^(10/31) = {num(uvr)}. Aplicar todo el 0,40% (t/d = 1) da el valor al final del periodo de calculo, no a los 10 dias.")

tpes = 1.05 * 1.045 - 1
add("Un credito de vivienda en UVR cobra UVR + 5% E.A. Si la inflacion esperada es 4,5% E.A., cual es la tasa efectiva anual del credito en pesos?",
    [pct(tpes, 3) + " E.A.", "9,500% E.A.", "0,500% E.A.", pct(1.05 / 1.045 - 1, 3) + " E.A."],
    "A",
    f"La tasa en pesos se obtiene combinando las tasas: (1+5%)(1+4,5%) - 1 = {pct(tpes, 3)} E.A. Sumar 5% + 4,5% = 9,5% ignora que se trata de dos tasas efectivas.")

ibr = 0.09 + 0.02
ibr_ea = (1 + ibr / 12) ** 12 - 1
add("Un credito esta pactado a IBR 1 mes + 2% N.M.V. Si el IBR a un mes vigente es 9% N.M.V., cual es la tasa efectiva anual del credito?",
    [pct(ibr_ea) + " E.A.", "11,00% E.A.", pct((1.09) * (1.02) - 1) + " E.A.", pct((1 + 0.09 / 12) ** 12 - 1 + 0.02) + " E.A."],
    "A",
    f"Como el IBR y el spread estan en los mismos terminos nominales, se suman linealmente: 9% + 2% = 11% N.M.V. Luego: periodica = 11%/12 = {pct(ibr / 12, 4)} M.V. y E.A. = (1+{pct(ibr / 12, 4)})^12 - 1 = {pct(ibr_ea)}. Combinar geometricamente (opcion de 11,18%) es el procedimiento del IPC, no del IBR.")

dtf = 0.08 + 0.03
ia = dtf / 4
iv = ia / (1 - ia)
dtf_ea = (1 + iv) ** 4 - 1
add("Una inversion paga DTF + 3% y la DTF vigente es 8% T.A. (nominal anual trimestre anticipado). Trabajando en base 360, cual es la tasa efectiva anual?",
    [pct(dtf_ea) + " E.A.", "11,00% E.A.", pct((1 + ia) ** 4 - 1) + " E.A.", pct(1.08 * 1.03 - 1) + " E.A."],
    "A",
    f"1) Tasa nominal total: 8% + 3% = 11% N.T.A. 2) Periodica anticipada: 11%/4 = {pct(ia, 4)} T.A. 3) Vencida: {pct(ia, 4)}/(1-{pct(ia, 4)}) = {pct(iv, 4)} T.V. 4) E.A. = (1+{pct(iv, 4)})^(360/90) - 1 = {pct(dtf_ea)}. Capitalizar la tasa anticipada sin convertirla a vencida da {pct((1 + ia) ** 4 - 1)}.")

ic = 1.01 * 1.04 * 1.02 * 1.01 * 1.005 - 1
add("Usando la formula de componentes de la tasa de interes ic = (1+ir)(1+if)(1+ip)(1+il)(1+iv) - 1, cual es la tasa comercial de un titulo con tasa real 1%, inflacion 4%, riesgo de credito 2%, riesgo de liquidez 1% y prima por vencimiento 0,5%, todas E.A.?",
    [pct(ic) + " E.A.", "8,50% E.A.", "4,00% E.A.", pct(1.04 * 1.02 - 1) + " E.A."],
    "A",
    f"ic = 1,01 x 1,04 x 1,02 x 1,01 x 1,005 - 1 = {pct(ic)} E.A. La suma simple de los componentes (8,50%) ignora que las tasas efectivas se combinan multiplicativamente.")

# ---------------------------------------------------------------- tasas
add("Segun la guia AMV, por que se dice que todos los intereses se pagan de manera vencida?",
    ["Porque la ley prohibe cobrar intereses anticipados en Colombia",
     "Porque siempre hay que invertir primero y despues se reciben los rendimientos; la tasa anticipada es solo una forma comercial de expresar la tasa vencida",
     "Porque las tasas anticipadas son siempre mayores que las vencidas",
     "Porque las tasas anticipadas solo existen para creditos hipotecarios"],
    "B",
    "En todos los casos hay que invertir primero y despues se reciben los rendimientos; la tasa anticipada es solo una manera comercial de expresar la tasa vencida, comun en operaciones de redescuento y factoring. Por eso, para capitalizar una tasa anticipada primero se convierte a vencida con iv = ia/(1-ia).")

ta = 0.03 / 1.03
add("Una compania de factoring quiere ganar el 3% trimestre vencido (T.V.) en el descuento de facturas a 90 dias. Que tasa trimestre anticipado (T.A.) debe cotizar?",
    [pct(ta, 4) + " T.A.", "3,0000% T.A.", pct(0.03 / 0.97, 4) + " T.A.", "2,9700% T.A."],
    "A",
    f"Se usa ia = iv/(1+iv) = 0,03/1,03 = {pct(ta, 4)} T.A. La formula iv = ia/(1-ia) hace la conversion inversa (de anticipada a vencida) y daria {pct(0.03 / 0.97, 4)}. La tasa anticipada siempre es menor que su equivalente vencida.")

recibe = 30e6 * (1 - 0.015)
ivf = 0.015 / 0.985
add("Una empresa descuenta una factura de $30.000.000 a 30 dias al 1,5% mes anticipado (M.A.). Cuanto recibe hoy y cual es la tasa mes vencido real de la operacion?",
    [f"{pesos(recibe)}; {pct(ivf, 4)} M.V.",
     f"{pesos(30e6 / 1.015)}; 1,5000% M.V.",
     f"{pesos(recibe)}; 1,5000% M.V.",
     f"{pesos(30e6)}; {pct(0.015 / 1.015, 4)} M.V."],
    "A",
    f"Los intereses se descuentan por anticipado: 30.000.000 x 1,5% = 450.000, luego recibe {pesos(recibe)}. La tasa real vencida es 450.000/{pesos(recibe)} = 0,015/(1-0,015) = {pct(ivf, 4)} M.V., mayor que la tasa anticipada pactada.")

isv = 1.12 ** 0.5 - 1
add("Un fondo reporta una rentabilidad del 12% E.A. Cuales son la tasa semestre vencido (S.V.) y la tasa nominal anual semestre vencido (N.A.S.V.) equivalentes?",
    [f"{pct(isv)} S.V. y {pct(2 * isv)} N.A.S.V.",
     "6,00% S.V. y 12,00% N.A.S.V.",
     f"{pct(isv)} S.V. y 12,00% N.A.S.V.",
     f"6,00% S.V. y {pct(1.06 ** 2 - 1)} N.A.S.V."],
    "A",
    f"Periodica = (1+0,12)^(1/2) - 1 = {pct(isv)} S.V.; nominal = {pct(isv)} x 2 = {pct(2 * isv)} N.A.S.V. Dividir 12%/2 = 6% solo es valido cuando se parte de una tasa nominal, no de una efectiva.")

ef3 = 1.025 ** 3 - 1
add("Una inversion paga 2,5% semestre vencido (S.V.) y el inversionista reinvierte los intereses durante 3 semestres. Cual es la tasa efectiva acumulada para los 3 semestres?",
    [pct(ef3), "7,50%", pct(1.025 ** 2 - 1), pct(1.025 ** 6 - 1)],
    "A",
    f"Con reinversion de intereses se aplica i_efectiva = (1+i_periodica)^n - 1 = (1,025)^3 - 1 = {pct(ef3)} para el periodo de 3 semestres. 7,50% (2,5% x 3) corresponderia a interes simple, sin reinversion.")

simple = 10e6 * 0.008 * 12
comp = 10e6 * (1.008 ** 12 - 1)
add("Un inversionista coloca $10.000.000 al 0,8% mes vencido durante 12 meses y RETIRA cada mes los intereses (no los reinvierte). Cuanto recibe en total por intereses en el ano?",
    [pesos(simple), pesos(comp), pesos(80_000), pesos(10e6 * 1.008 ** 12)],
    "A",
    f"Al retirar los intereses cada mes no hay capitalizacion: es interes simple. Interes mensual = 10.000.000 x 0,8% = 80.000; en 12 meses = {pesos(simple)}. {pesos(comp)} seria el interes compuesto, si se reinvirtieran los intereses.")

vpc = 105.5 / 1.09 ** (200 / 365)
add("A un CDT le faltan 200 dias para vencer y al vencimiento pagara el 105,50% de su valor nominal (capital mas intereses). Si en el mercado secundario se negocia a una tasa del 9% E.A. (base 365), cual es su precio de compra como porcentaje del nominal?",
    [num(vpc) + "%", num(105.5 / (1 + 0.09 * 200 / 365)) + "%", num(105.5 / 1.09) + "%", num(100 / 1.09 ** (200 / 365)) + "%"],
    "A",
    f"Precio = VF/(1+i)^(dias/365) = 105,50/1,09^(200/365) = {num(vpc)}%. Descontar el 100% en lugar del valor que realmente se recibira (105,50%) omite los intereses del CDT.")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(Q, fh, ensure_ascii=False, indent=2)
print(len(Q), "preguntas")
for q in Q:
    print(q["id"], q["respuesta"], "|", q["opciones"][q["respuesta"]][:70])

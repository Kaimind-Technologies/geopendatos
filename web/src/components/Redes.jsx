import { useEffect, useMemo, useState } from "react";
import { FiAlertCircle, FiCheck, FiCode, FiX } from "react-icons/fi";
import { ENLACES, REDES } from "../cifras";
import { useI18n } from "../i18n";
import Section from "./Section";

const MAX_RESULTADOS = 30;
const BASE = import.meta.env.BASE_URL;

// Sin tildes ni mayúsculas: "Mérida" y "merida" son la misma búsqueda
const norm = (x) => (x ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();

const INDICE = REDES.indice.map((r) => ({ ...r, _ciudad: norm(r.ciudad) }));

function buscar(q) {
  const texto = norm(q);
  if (!texto) return [];
  const asn = texto.match(/^(?:as)?\s*(\d+)$/);
  if (asn) {
    const d = asn[1];
    const hits = INDICE.filter((r) => String(r.asn).startsWith(d));
    // El ASN exacto va primero
    return hits.sort((a, b) => (String(b.asn) === d) - (String(a.asn) === d));
  }
  return INDICE.filter((r) => r._ciudad.includes(texto));
}

// Valor o rango con raya, según el embudo de la API
function valorEmbudo(e, num) {
  const r = e.rango;
  if (r && r[0] !== r[1]) return `${num(r[0])}–${num(r[1])}`;
  return num(e.valor);
}

// ✓/✗ siempre con texto, nunca solo color
function Estado({ ok, si, no }) {
  const Icono = ok ? FiCheck : FiX;
  return (
    <span className={`inline-flex items-center gap-1.5 font-medium ${ok ? "text-accent" : "text-ink-muted"}`}>
      <Icono className="h-4 w-4 shrink-0" aria-hidden="true" />
      {ok ? si : no}
    </span>
  );
}

function Etiqueta({ children }) {
  return (
    <span className="inline-flex items-center rounded-md border border-line px-1.5 py-0.5 font-code text-[0.7rem] font-semibold uppercase tracking-wider text-eyebrow">
      {children}
    </span>
  );
}

function Fila({ etiqueta, children }) {
  return (
    <div className="grid gap-1 border-t border-line py-3 first:border-t-0 sm:grid-cols-[14rem_1fr] sm:gap-4">
      <dt className="text-sm text-ink-muted">{etiqueta}</dt>
      <dd className="min-w-0 text-sm text-ink">{children}</dd>
    </div>
  );
}

function Ficha({ asn }) {
  const { t, num } = useI18n();
  const s = t.redes;
  const f = s.ficha;
  const url = `${ENLACES.apiRel}/redes/asn/${asn}.json`;
  const [estado, setEstado] = useState({ asn, datos: null, error: false });
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    const ctl = new AbortController();
    fetch(url, { signal: ctl.signal })
      .then((r) => {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      })
      .then((datos) => setEstado({ asn, datos, error: false }))
      .catch((e) => {
        if (e.name !== "AbortError") setEstado({ asn, datos: null, error: true });
      });
    return () => ctl.abort();
  }, [asn, url, intento]);

  const listo = estado.asn === asn;
  const d = listo ? estado.datos : null;
  const fecha = (iso) => {
    const [a, m, dia] = iso.split("-").map(Number);
    return f.fecha(dia, f.meses[m - 1], a);
  };

  return (
    <div className="rounded-2xl border border-line bg-card p-5 sm:p-8" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="font-display text-2xl text-ink">
          {f.titulo} AS{asn}
        </h3>
        <a
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-accent hover:underline"
        >
          <FiCode className="h-4 w-4" aria-hidden="true" />
          {f.verJson}
        </a>
      </div>

      {!d && listo && estado.error && (
        <p role="alert" className="mt-5 flex flex-wrap items-center gap-3 text-sm text-ink">
          <FiAlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          {s.error}
          <button
            type="button"
            onClick={() => {
              setEstado({ asn: null, datos: null, error: false });
              setIntento((n) => n + 1);
            }}
            className="rounded-lg border border-line px-3 py-1 font-medium text-accent hover:border-accent"
          >
            {s.reintentar}
          </button>
        </p>
      )}
      {!d && !(listo && estado.error) && <p className="mt-5 text-sm text-ink-muted">{s.cargando}</p>}

      {d && (
        <>
          {d.nunca_vista && (
            <div className="mt-3 flex flex-wrap gap-2">
              <Etiqueta>{f.nuncaVista}</Etiqueta>
            </div>
          )}
          <dl className="mt-4">
            <Fila etiqueta={f.asignacion}>{fecha(d.fecha_asignacion)}</Fila>
            <Fila etiqueta={f.sede}>
              {[d.sede.ciudad, d.sede.unidad].filter(Boolean).join(" · ") || s.sinSede}
              <span className="mt-1 block text-ink-muted">{f.sedeAviso}</span>
            </Fila>
            <Fila etiqueta={f.visibilidad}>
              <span className="flex flex-wrap gap-x-6 gap-y-1">
                <span>
                  {f.ris}: <Estado ok={d.visible_ris} si={f.si} no={f.no} />
                </span>
                <span>
                  {f.routeviews}: <Estado ok={d.visible_routeviews} si={f.si} no={f.no} />
                </span>
              </span>
            </Fila>
            <Fila etiqueta={f.ventana}>{f.ventanaDe(num(d.dias_visible_ventana), num(d.dias_ventana))}</Fila>
            <Fila etiqueta={f.fotos}>
              {d.primera_visibilidad ? (
                <>
                  {f.primera}: {d.primera_visibilidad} · {f.ultima}: {d.ultima_visibilidad}
                </>
              ) : (
                f.nunca
              )}
            </Fila>
            <Fila etiqueta={f.prefijos}>
              {f.ipv4}: {num(d.prefijos.ipv4)} · {f.ipv6}: {num(d.prefijos.ipv6)}
            </Fila>
            <Fila etiqueta={f.espacio}>
              {num(d.espacio_ipv4_24)} {f.bloques24}
            </Fila>
            <Fila etiqueta={f.anunciaIpv6}>
              <Estado ok={d.anuncia_ipv6} si={f.afirma} no={f.niega} />
            </Fila>
            <Fila etiqueta={f.otroPais}>
              <Estado ok={d.ipv4_solo_registrado_fuera_de_ve} si={f.afirma} no={f.niega} />
              <span className="mt-1 block text-ink-muted">{f.otroPaisAviso}</span>
            </Fila>
            <Fila etiqueta={f.vecinos}>
              {d.vecinos_aguas_arriba.length ? (
                <span className="flex flex-wrap gap-2">
                  {d.vecinos_aguas_arriba.map((v) => (
                    <span key={v.asn} className="rounded-md border border-line px-2 py-0.5 font-code text-xs">
                      AS{v.asn} · {v.pais}
                    </span>
                  ))}
                </span>
              ) : (
                f.ninguno
              )}
              <span className="mt-1 block text-ink-muted">{f.vecinosAviso}</span>
            </Fila>
            <Fila etiqueta={f.abajo}>{num(d.redes_ve_aguas_abajo)}</Fila>
            <Fila etiqueta={f.tipo}>
              {f.tipos[d.tipo_provisional] ?? d.tipo_provisional} <Etiqueta>{f.provisional}</Etiqueta>
            </Fila>
          </dl>
        </>
      )}
    </div>
  );
}

export default function Redes() {
  const { t, lang, num } = useI18n();
  const s = t.redes;
  const [q, setQ] = useState("");
  const [asn, setAsn] = useState(null);
  const hits = useMemo(() => buscar(q), [q]);
  const mostrados = hits.slice(0, MAX_RESULTADOS);
  const a = REDES.atribucion;

  return (
    <Section id={s.id} eyebrow={s.eyebrow} titulo={s.titulo} intro={s.intro}>
      <h3 className="sr-only">{s.embudoTitulo}</h3>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {REDES.embudo.map((e) => {
          const etiqueta = e.estado === "con_advertencia" ? (s.estadoEtiquetas[e.id] ?? s.estadoGenerico) : null;
          return (
            <li key={e.id} className="flex flex-col rounded-2xl border border-line bg-card p-5">
              <span className="font-code text-xs font-semibold tracking-widest text-eyebrow">{e.nombre[lang]}</span>
              <span className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="font-display text-3xl text-ink">{valorEmbudo(e, num)}</span>
                {etiqueta && <Etiqueta>{etiqueta}</Etiqueta>}
              </span>
              <span className="mt-2 block h-0.5 w-8 rounded-full bg-kgreen" aria-hidden="true" />
              <span className="mt-2 text-sm leading-relaxed text-ink-muted">{e.definicion[lang]}</span>
              {etiqueta && s.estadoNotas[e.id] && (
                <span className="mt-2 text-xs leading-relaxed text-ink-muted">{s.estadoNotas[e.id]}</span>
              )}
            </li>
          );
        })}
      </ul>

      <div className="mt-12 grid gap-8 lg:grid-cols-[minmax(0,22rem)_1fr]">
        <div className="min-w-0">
          <label htmlFor="buscar-red" className="text-sm font-semibold text-ink">
            {s.etiqueta}
          </label>
          <input
            id="buscar-red"
            type="search"
            inputMode="search"
            autoComplete="off"
            value={q}
            onChange={(ev) => setQ(ev.target.value)}
            placeholder={s.placeholder}
            aria-describedby="buscar-red-ayuda"
            className="mt-2 w-full rounded-xl border border-line bg-card px-4 py-3 text-ink placeholder:text-ink-muted/70 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          />
          <p id="buscar-red-ayuda" className="mt-2 text-xs text-ink-muted">
            {s.ayuda}
          </p>

          {!q.trim() ? (
            <div className="mt-6">
              <p className="k-eyebrow">{s.ejemplosTitulo}</p>
              <ul className="mt-3 flex flex-wrap gap-2">
                {s.ejemplos.map((ej) => (
                  <li key={ej.etiqueta}>
                    <button
                      type="button"
                      onClick={() => {
                        setQ(ej.q);
                        if (/^\d+$/.test(ej.q)) setAsn(Number(ej.q));
                      }}
                      className="rounded-lg border border-line px-3 py-1.5 font-code text-xs font-semibold text-accent transition-colors hover:border-accent"
                    >
                      {ej.etiqueta}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <div className="mt-6">
              <p role="status" className="text-sm text-ink-muted">
                {hits.length ? s.resultados(mostrados.length, hits.length, MAX_RESULTADOS) : s.sinResultados}
              </p>
              {mostrados.length > 0 && (
                <ul aria-label={s.lista} className="mt-3 max-h-[28rem] space-y-2 overflow-y-auto pr-1">
                  {mostrados.map((r) => (
                    <li key={r.asn}>
                      <button
                        type="button"
                        onClick={() => setAsn(r.asn)}
                        aria-pressed={asn === r.asn}
                        className={`w-full rounded-xl border bg-card p-3 text-left transition-colors hover:border-accent ${
                          asn === r.asn ? "border-accent" : "border-line"
                        }`}
                      >
                        <span className="flex items-center justify-between gap-3">
                          <span className="font-code text-sm font-semibold text-accent">AS{r.asn}</span>
                          <span
                            className={`inline-flex items-center gap-1 text-xs font-medium ${r.visible_hoy ? "text-accent" : "text-ink-muted"}`}
                          >
                            {r.visible_hoy ? <FiCheck className="h-3.5 w-3.5" aria-hidden="true" /> : <FiX className="h-3.5 w-3.5" aria-hidden="true" />}
                            {r.visible_hoy ? s.visibleHoy : s.noVisibleHoy}
                          </span>
                        </span>
                        <span className="mt-1 block text-sm text-ink">
                          {[r.ciudad, r.unidad].filter(Boolean).join(" · ") || s.sinSede}
                        </span>
                        <span className="block text-xs text-ink-muted">
                          {s.asignada} {r.anio_asignacion}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div className="min-w-0">{asn && <Ficha asn={asn} />}</div>
      </div>

      <aside aria-labelledby="atribucion-titulo" className="mt-12 rounded-2xl border border-line bg-card p-5 sm:p-6">
        <h3 id="atribucion-titulo" className="k-eyebrow">
          {s.atribucion.titulo}
        </h3>
        <div className="mt-4 grid gap-6 lg:grid-cols-2">
          <div className="min-w-0">
            <a href={a.ripe_ris.enlace} target="_blank" rel="noopener noreferrer" className="inline-block rounded-md bg-white p-2">
              <img src={`${BASE}logos/ripe-ncc.svg`} alt={s.atribucion.ripeAlt} className="h-8 w-auto" />
            </a>
            <p lang="en" className="mt-3 text-xs leading-relaxed text-ink-muted">
              {a.ripe_ris.texto}
            </p>
          </div>
          <div className="min-w-0">
            <a href={a.routeviews.enlace} target="_blank" rel="noopener noreferrer" className="inline-block rounded-md bg-white p-1">
              <img src={`${BASE}logos/routeviews.svg`} alt={s.atribucion.rvAlt} className="h-14 w-auto" />
            </a>
            <p lang="en" className="mt-3 text-xs leading-relaxed text-ink-muted">
              {a.routeviews.texto}
            </p>
            <p className="mt-2 text-xs text-ink-muted">
              {s.atribucion.doi}:{" "}
              <a
                href={`https://doi.org/${a.routeviews.doi}`}
                target="_blank"
                rel="noopener noreferrer"
                className="font-code text-accent hover:underline"
              >
                {a.routeviews.doi}
              </a>
            </p>
          </div>
        </div>
        <p className="mt-4 text-xs text-ink-muted">{s.atribucion.nota}</p>
      </aside>
    </Section>
  );
}

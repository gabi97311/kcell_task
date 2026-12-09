import { useState } from "react";
import { Ban, PhoneCall, Plus, Radio, Wand2, Wifi } from "lucide-react";
import { api, ApiError } from "../api";
import type { Tariff } from "../types";

interface TariffsTabProps {
  tariffs: Tariff[];
  isAdmin: boolean;
  activeOnly: boolean;
  onToggleActiveOnly: (value: boolean) => void;
  onChanged: () => Promise<void>;
}

const SAMPLE_TARIFFS = [
  {
    name: "Activ 30 ГБ",
    minutes_to_other_networks: 120,
    internet_gb: 30,
  },
  {
    name: "Kcell Премиум 50 ГБ",
    minutes_to_other_networks: 250,
    internet_gb: 50,
  },
  {
    name: "Базовый 15 ГБ",
    minutes_to_other_networks: 60,
    internet_gb: 15,
  },
];

export function TariffsTab({
  tariffs,
  isAdmin,
  activeOnly,
  onToggleActiveOnly,
  onChanged,
}: TariffsTabProps) {
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [minutes, setMinutes] = useState("120");
  const [internetGb, setInternetGb] = useState("30");
  const [sampleIdx, setSampleIdx] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function fillSample() {
    const sample = SAMPLE_TARIFFS[sampleIdx % SAMPLE_TARIFFS.length];
    setSampleIdx((i) => i + 1);
    setName(sample.name);
    setMinutes(String(sample.minutes_to_other_networks));
    setInternetGb(String(sample.internet_gb));
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await api.createTariff({
        name,
        minutes_to_other_networks: Number(minutes),
        internet_gb: Number(internetGb),
      });
      setName("");
      setShowForm(false);
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка создания тарифа");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeactivate(id: number) {
    setError(null);
    try {
      await api.deactivateTariff(id);
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка деактивации");
    }
  }

  return (
    <div className="stack">
      <div className="toolbar">
        <div className="toolbar-left">
          <label className="checkbox">
            <input
              type="checkbox"
              checked={activeOnly}
              onChange={(e) => onToggleActiveOnly(e.target.checked)}
            />
            <span>Только активные</span>
          </label>
        </div>

        {isAdmin && (
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              setShowForm((v) => !v);
              setError(null);
            }}
          >
            <Plus size={16} /> Добавить тариф
          </button>
        )}
      </div>

      {error && <div className="alert error">{error}</div>}

      {showForm && isAdmin && (
        <form onSubmit={handleCreate} className="card form-card">
          <div className="card-header">
            <h3>
              <Radio size={17} /> Новый тариф
            </h3>
            <button type="button" className="btn small ghost" onClick={fillSample}>
              <Wand2 size={14} /> Заполнить пример
            </button>
          </div>

          <div className="form-grid">
            <label className="field span-2">
              <span>Название тарифа</span>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Activ 30 ГБ"
              />
            </label>

            <label className="field">
              <span>Минуты на другие сети</span>
              <input
                type="number"
                required
                min={0}
                value={minutes}
                onChange={(e) => setMinutes(e.target.value)}
              />
            </label>

            <label className="field">
              <span>Интернет (ГБ)</span>
              <input
                type="number"
                required
                min={0}
                value={internetGb}
                onChange={(e) => setInternetGb(e.target.value)}
              />
            </label>
          </div>

          <div className="form-actions">
            <button
              type="button"
              className="btn ghost"
              onClick={() => setShowForm(false)}
            >
              Отмена
            </button>
            <button type="submit" className="btn primary" disabled={saving}>
              {saving ? "Сохранение..." : "Создать тариф"}
            </button>
          </div>
        </form>
      )}

      {tariffs.length === 0 ? (
        <div className="card empty-state">
          <Radio size={26} />
          <h3>Тарифов пока нет</h3>
          <p>Добавьте тариф с минутами и ГБ — потом его можно выбрать при генерации PDF.</p>
        </div>
      ) : (
        <div className="cards-grid">
          {tariffs.map((tariff) => (
            <div
              key={tariff.id}
              className={`card tariff-card ${!tariff.is_active ? "inactive" : ""}`}
            >
              <div className="tariff-card-top">
                <h4>{tariff.name}</h4>
                <span className={`chip ${tariff.is_active ? "ok" : "danger"}`}>
                  {tariff.is_active ? "Активен" : "Архив"}
                </span>
              </div>

              <div className="tariff-metrics">
                <div>
                  <PhoneCall size={15} />
                  <span>{tariff.minutes_to_other_networks} мин</span>
                </div>
                <div>
                  <Wifi size={15} />
                  <span>{tariff.internet_gb} ГБ</span>
                </div>
              </div>

              <div className="tariff-card-footer">
                <span className="muted num">ID #{tariff.id}</span>
                {isAdmin && tariff.is_active && (
                  <button
                    type="button"
                    className="btn small danger-ghost"
                    onClick={() => handleDeactivate(tariff.id)}
                  >
                    <Ban size={14} /> В архив
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

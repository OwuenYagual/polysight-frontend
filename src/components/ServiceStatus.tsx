import {CheckCircle, WarningCircle, XCircle} from '@phosphor-icons/react';

interface ServiceStatusProps {
  label: string;
  state: string;
  duration?: number | null;
}

const stateCopy: Record<string, string> = {
  available: 'Disponible',
  unavailable: 'No disponible',
  timeout: 'Tiempo agotado',
  invalid_response: 'Respuesta inválida',
  pending: 'Esperando',
};

export function ServiceStatus({label, state, duration}: ServiceStatusProps) {
  const Icon = state === 'available' ? CheckCircle : state === 'pending' ? WarningCircle : XCircle;
  return (
    <div className={`service-status service-status--${state}`}>
      <Icon size={22} weight="regular" aria-hidden="true" />
      <div>
        <strong>{label}</strong>
        <span>
          {stateCopy[state] ?? state}
          {duration != null ? `, ${duration} ms` : ''}
        </span>
      </div>
    </div>
  );
}

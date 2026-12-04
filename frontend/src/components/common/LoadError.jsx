import Alert from './Alert'
import Button from './Button'

export default function LoadError({ message, onRetry }) {
  return (
    <Alert title="Could not load this page">
      <p>{message}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" className="mt-3" onClick={onRetry}>
          Try again
        </Button>
      )}
    </Alert>
  )
}

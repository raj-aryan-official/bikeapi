/**
 * Custom application error with HTTP status code and optional validation details.
 */
class AppError extends Error {
  constructor(statusCode, message, details = null) {
    super(message);
    this.name = 'AppError';
    this.statusCode = statusCode;
    this.details = details;
  }
}

/**
 * Sends a consistent JSON success response.
 */
function sendSuccess(res, data, meta = null, statusCode = 200) {
  const payload = {
    success: true,
    data,
  };
  if (meta) {
    payload.meta = meta;
  }
  return res.status(statusCode).json(payload);
}

/**
 * Sends a consistent JSON error response.
 */
function sendError(res, statusCode, message, details = null) {
  const payload = {
    success: false,
    error: {
      statusCode,
      message,
    },
  };
  if (details) {
    payload.error.details = details;
  }
  return res.status(statusCode).json(payload);
}

module.exports = {
  AppError,
  sendSuccess,
  sendError,
};

const { AppError, sendError } = require('../utils/apiResponse');

/**
 * Handles requests to unknown routes with a structured 404 JSON payload.
 */
function notFoundHandler(req, res) {
  return sendError(res, 404, `Route '${req.method} ${req.originalUrl}' not found.`);
}

/**
 * Global Express error-handling middleware.
 */
function errorHandler(err, _req, res, _next) {
  if (err instanceof AppError) {
    return sendError(res, err.statusCode, err.message, err.details);
  }

  if (err && err.type === 'entity.parse.failed') {
    return sendError(res, 400, 'Invalid JSON request payload.');
  }

  console.error('[Unhandled Error]', err);
  return sendError(res, 500, 'Internal server error.');
}

module.exports = {
  notFoundHandler,
  errorHandler,
};

import { CommentRender } from './types';

const ESCAPES: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => ESCAPES[c]);
}

/**
 * Comment markup: **bold**, _italic_, `code`, [label](https://…), @mentions and line breaks.
 * The body is escaped first; only the fixed tags below are produced, and links must be http(s).
 */
const commentRender: CommentRender = (body) => {
  let html = escapeHtml(body);
  html = html.replace(/`([^`\n]{1,200})`/g, '<code>$1</code>');
  html = html.replace(/\*\*([^*\n]{1,200})\*\*/g, '<strong>$1</strong>');
  html = html.replace(/(^|[\s(])_([^_\n]{1,200})_(?=$|[\s).,!?])/g, '$1<em>$2</em>');
  html = html.replace(/\[([^\]\n]{1,120})\]\((https?:\/\/[^\s)]{1,500})\)/g, (_m, label: string, url: string) => {
    return `<a href="${url}" rel="noopener noreferrer nofollow" target="_blank">${label}</a>`;
  });
  html = html.replace(/(^|\s)@([a-z0-9._-]{2,40})/gi, '$1<span class="mention">@$2</span>');
  return html.replace(/\r?\n/g, '<br>');
};

export default commentRender;

export function pluralize(count: number, singular: string, plural = `${singular}s`) {
  return `${count} ${count === 1 ? singular : plural}`;
}

export function truncate(value: string, length = 80) {
  return value.length > length ? `${value.slice(0, length - 1)}...` : value;
}

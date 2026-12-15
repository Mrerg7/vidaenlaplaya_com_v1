import { SITE } from '../consts';

export interface FaqItem {
  readonly question: string;
  readonly answer: string;
}

const siteId = `${SITE.url}/#website`;
const productId = `${SITE.url}/#domain`;

export function websiteNode() {
  return {
    '@type': 'WebSite',
    '@id': siteId,
    name: SITE.domain,
    alternateName: SITE.name,
    url: `${SITE.url}/`,
    description: SITE.description,
    inLanguage: 'en-US',
  };
}

export function productNode() {
  return {
    '@type': 'Product',
    '@id': productId,
    name: SITE.domain,
    category: 'Domain Name',
    brand: { '@type': 'Brand', name: SITE.name },
    description:
      'vidaenlaplaya.com is a domain name offered for acquisition as a domain-only sale. Serious offers considered. Illustrative concept preview; not an operating business.',
    url: `${SITE.url}/`,
    image: SITE.ogImage,
    offers: {
      '@type': 'Offer',
      url: `${SITE.url}/acquire/`,
      availability: 'https://schema.org/InStock',
      description:
        'Serious offers considered. Domain-only sale closed through an escrow provider chosen by buyer and seller.',
    },
  };
}

export function webPageNode(opts: {
  path: string;
  title: string;
  description: string;
}) {
  const fullUrl = opts.path === '/' ? `${SITE.url}/` : `${SITE.url}${opts.path}`;
  return {
    '@type': 'WebPage',
    '@id': `${fullUrl}#webpage`,
    url: fullUrl,
    name: opts.title,
    description: opts.description,
    inLanguage: 'en-US',
    isPartOf: { '@id': siteId },
    about: { '@id': productId },
    dateModified: SITE.updated,
  };
}

export function breadcrumbNode(items: { name: string; path: string }[]) {
  return {
    '@type': 'BreadcrumbList',
    itemListElement: items.map((item, index) => ({
      '@type': 'ListItem',
      position: index + 1,
      name: item.name,
      item: item.path === '/' ? `${SITE.url}/` : `${SITE.url}${item.path}`,
    })),
  };
}

export function faqNode(faqs: readonly FaqItem[]) {
  return {
    '@type': 'FAQPage',
    mainEntity: faqs.map((faq) => ({
      '@type': 'Question',
      name: faq.question,
      acceptedAnswer: {
        '@type': 'Answer',
        text: faq.answer,
      },
    })),
  };
}

export function articleNode(opts: {
  path: string;
  title: string;
  description: string;
  publishedTime: string;
  modifiedTime?: string;
}) {
  const fullUrl = `${SITE.url}${opts.path}`;
  return {
    '@type': 'Article',
    headline: opts.title,
    description: opts.description,
    url: fullUrl,
    image: SITE.ogImage,
    datePublished: opts.publishedTime,
    dateModified: opts.modifiedTime ?? opts.publishedTime,
    mainEntityOfPage: { '@id': `${fullUrl}#webpage` },
    about: { '@id': productId },
  };
}

export function graph(nodes: Record<string, unknown>[]) {
  return {
    '@context': 'https://schema.org',
    '@graph': nodes,
  };
}

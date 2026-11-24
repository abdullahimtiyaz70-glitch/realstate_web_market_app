import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Plus,
  ArrowUpRight,
  Building2,
  Eye,
  EyeOff,
  Pencil,
  Trash2,
  Search,
  MessageSquare,
  UserRound,
  ArrowRight,
  CircleCheck,
  House,
  X,
} from 'lucide-react';
import { useStore } from './store';
import { api, json } from './api';
import { EmptyState, Loading, Modal, SignInGate } from './components';
import { Inquiries } from './PropertyPages';
import { price, propertyTypes, type Property, type Inquiry } from './types';

type Provider = { id: number; name: string; email: string };
export default function Dashboard() {
  const { user, ready } = useStore();
  if (!ready) return <Loading />;
  if (!user)
    return (
      <section className="page-width">
        <SignInGate text="Sign in with a provider or administrator account to manage properties." />
      </section>
    );
  if (user.role === 'seeker')
    return (
      <section className="page-width">
        <EmptyState
          title="Your next chapter is out there."
          text="This dashboard is for property providers and administrators. Your saved homes and inquiries have their own space."
          action={
            <Link to="/saved" className="button">
              See your saved homes
              <ArrowRight size={17} />
            </Link>
          }
        />
      </section>
    );
  return <DashboardContent />;
}
function DashboardContent() {
  const { user, notify } = useStore();
  const admin = user!.role === 'admin';
  const [params, setParams] = useSearchParams();
  const [properties, setProperties] = useState<Property[]>([]);
  const [newInquiries, setNewInquiries] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('properties');
  const [search, setSearch] = useState('');
  const [visibility, setVisibility] = useState('all');
  const [editing, setEditing] = useState<Property | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Property | null>(null);
  const [assigning, setAssigning] = useState<Property | null>(null);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (params.get('create') === 'true') {
      setEditing('new');
      setParams({}, { replace: true });
    }
  }, [params, setParams]);
  useEffect(() => {
    let active = true;
    Promise.all([
      api<{ properties: Property[] }>('/manage/properties'),
      api<{ inquiries: Inquiry[] }>('/inquiries'),
    ])
      .then(([p, i]) => {
        if (active) {
          setProperties(p.properties);
          setNewInquiries(i.inquiries.filter((v) => v.status === 'new').length);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    if (admin)
      api<{ providers: Provider[] }>('/manage/providers')
        .then((d) => {
          if (active) setProviders(d.providers);
        })
        .catch((e) => notify(e.message));
    return () => {
      active = false;
    };
  }, [admin, notify]);
  const filtered = properties.filter(
    (p) =>
      `${p.title} ${p.location} ${p.ownerName}`.toLowerCase().includes(search.toLowerCase()) &&
      (visibility === 'all' ||
        (visibility === 'active' && p.active) ||
        (visibility === 'inactive' && !p.active)),
  );
  async function moderate(p: Property) {
    setBusy(true);
    try {
      const d = await api<{ property: Property }>(
        `/properties/${p.id}/moderation`,
        json('PATCH', { active: !p.active }),
      );
      setProperties((items) =>
        items.map((item) => (item.id === p.id ? { ...item, ...d.property } : item)),
      );
      notify(
        p.active
          ? 'Listing deactivated. It is hidden from discovery.'
          : 'Listing restored to discovery.',
      );
    } catch (e) {
      notify((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function remove(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    const confirmation = new FormData(e.currentTarget).get('confirmation');
    try {
      await api(`/properties/${deleting!.id}`, json('DELETE', { confirmation }));
      setProperties((items) => items.filter((p) => p.id !== deleting!.id));
      setDeleting(null);
      notify('Property permanently deleted.');
    } catch (e) {
      notify((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function assign(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    const ownerId = Number(new FormData(e.currentTarget).get('ownerId'));
    try {
      await api(`/properties/${assigning!.id}/moderation`, json('PATCH', { ownerId }));
      setProperties((items) =>
        items.map((p) =>
          p.id === assigning!.id
            ? { ...p, ownerId, ownerName: providers.find((v) => v.id === ownerId)?.name }
            : p,
        ),
      );
      setAssigning(null);
      notify('Listing owner updated.');
    } catch (e) {
      notify((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="page-width dashboard-page">
      <div className="dashboard-heading">
        <div>
          <div className="eyebrow">{admin ? 'THE BIGGER PICTURE' : 'YOUR PROPERTY WORKSPACE'}</div>
          <h1>
            {admin ? 'A well-kept marketplace.' : `Hello, ${user!.name.split(' ')[0]}.`}
            <span>{admin ? '' : ' ✳'}</span>
          </h1>
          <p className="lead">
            {admin
              ? 'Keep listings organised, owners connected, and discoveries moving.'
              : 'Great spaces. Good conversations. Manage it all from here.'}
          </p>
        </div>
        <button className="button" onClick={() => setEditing('new')}>
          <Plus size={18} />
          Add a property
        </button>
      </div>
      <div className="dashboard-stats">
        {[
          [Building2, properties.length, admin ? 'Total properties' : 'Your properties'],
          [Eye, properties.filter((p) => p.active).length, 'Active listings'],
          [
            CircleCheck,
            properties.filter((p) => p.active && p.status === 'available').length,
            'Available spaces',
          ],
          [MessageSquare, newInquiries, 'Awaiting your reply'],
        ].map(([Icon, number, label]) => {
          const StatIcon = Icon as typeof House;
          return (
            <div key={String(label)}>
              <span>
                <StatIcon size={20} />
              </span>
              <strong>{String(number)}</strong>
              <p>{String(label)}</p>
            </div>
          );
        })}
      </div>
      <div className="dashboard-tabs">
        <button
          className={tab === 'properties' ? 'active' : ''}
          onClick={() => setTab('properties')}
        >
          <Building2 size={17} />
          {admin ? 'All properties' : 'Your properties'}
        </button>
        <button className={tab === 'inquiries' ? 'active' : ''} onClick={() => setTab('inquiries')}>
          <MessageSquare size={17} />
          Inquiries{newInquiries > 0 && <span>{newInquiries}</span>}
        </button>
        <span>{admin ? 'Administrator' : 'Provider'} workspace</span>
      </div>
      {tab === 'inquiries' ? (
        <Inquiries
          embedded
          onUpdated={(wasNew) => {
            if (wasNew) setNewInquiries((count) => Math.max(0, count - 1));
          }}
        />
      ) : (
        <>
          <div className="dashboard-search">
            <label>
              <Search size={18} />
              <input
                aria-label="Search managed listings"
                placeholder="Search by property, neighbourhood, or owner…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              {search && (
                <button
                  className="icon-button"
                  aria-label="Clear listing search"
                  onClick={() => setSearch('')}
                >
                  <X size={15} />
                </button>
              )}
            </label>
            <select
              aria-label="Filter listing visibility"
              value={visibility}
              onChange={(e) => setVisibility(e.target.value)}
            >
              <option value="all">All listings</option>
              <option value="active">Active listings</option>
              <option value="inactive">Deactivated</option>
            </select>
          </div>
          {loading ? (
            <Loading />
          ) : error ? (
            <p className="form-error">{error}</p>
          ) : filtered.length ? (
            <div className="management-list">
              {filtered.map((p) => (
                <article
                  className={`management-card ${!p.active ? 'inactive-listing' : ''}`}
                  key={p.id}
                >
                  <Link to={`/properties/${p.id}`} className="management-photo">
                    <img src={p.images[0]} alt={p.title} />
                  </Link>
                  <div className="management-details">
                    <div>
                      <span className="type-label">
                        {p.type} · For {p.transactionType === 'buy' ? 'sale' : 'rent'}
                      </span>
                      <span className={`status-pill ${p.active ? 'replied' : 'closed'}`}>
                        {p.active ? p.status : 'Deactivated'}
                      </span>
                    </div>
                    <Link to={`/properties/${p.id}`}>
                      <h3>
                        {p.title}
                        <ArrowUpRight size={15} />
                      </h3>
                    </Link>
                    <p>
                      {p.location}, Bengaluru · {p.area.toLocaleString()} sq.ft
                    </p>
                    <strong>{price(p)}</strong>
                    {admin && (
                      <button className="owner-button" onClick={() => setAssigning(p)}>
                        <UserRound size={13} />
                        {p.ownerName || 'Administrator'}
                        <Pencil size={11} />
                      </button>
                    )}
                  </div>
                  <div className="management-actions">
                    <button
                      className="button outline small"
                      disabled={!p.active && !admin}
                      onClick={() => setEditing(p)}
                    >
                      <Pencil size={14} />
                      Edit
                    </button>
                    {admin && (
                      <button
                        className="icon-button"
                        aria-label={`${p.active ? 'Deactivate' : 'Restore'} ${p.title}`}
                        title={p.active ? 'Deactivate listing' : 'Restore listing'}
                        disabled={busy}
                        onClick={() => void moderate(p)}
                      >
                        {p.active ? <EyeOff size={17} /> : <Eye size={17} />}
                      </button>
                    )}
                    <button
                      className="icon-button danger-text"
                      aria-label={`Delete ${p.title}`}
                      title="Permanently delete"
                      onClick={() => setDeleting(p)}
                    >
                      <Trash2 size={17} />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <EmptyState
              title="There’s room for something new."
              text={
                search
                  ? 'No listings match this search.'
                  : 'Add your first property and start connecting with seekers.'
              }
              action={
                <button className="button" onClick={() => setEditing('new')}>
                  <Plus size={17} />
                  Add a property
                </button>
              }
            />
          )}
        </>
      )}
      {editing && (
        <ListingEditor
          property={editing === 'new' ? undefined : editing}
          close={() => setEditing(null)}
          saved={(p) => {
            setProperties((items) =>
              editing === 'new'
                ? [p, ...items]
                : items.map((item) => (item.id === p.id ? { ...item, ...p } : item)),
            );
            setEditing(null);
          }}
        />
      )}
      {deleting && (
        <Modal title="Delete this property?" close={() => setDeleting(null)}>
          <p className="muted">
            This permanently deletes the listing, its saved-home records, and related inquiries.
            This action cannot be undone.
            {admin && ' You can deactivate it instead to hide it temporarily.'}
          </p>
          <form className="form-stack" onSubmit={remove}>
            <label>
              Type “{deleting.title}” to confirm
              <input name="confirmation" required autoComplete="off" />
            </label>
            <button className="button danger full" disabled={busy}>
              <Trash2 size={16} />
              {busy ? 'Deleting…' : 'Permanently delete property'}
            </button>
          </form>
        </Modal>
      )}
      {assigning && (
        <Modal title="Connect this listing to its owner." close={() => setAssigning(null)}>
          <p className="muted">
            Assign {assigning.title} to a provider. Its inquiries will follow the new ownership.
          </p>
          <form className="form-stack" onSubmit={assign}>
            <label>
              Provider
              <select name="ownerId" defaultValue={assigning.ownerId} required>
                <option value="" disabled>
                  Choose a provider
                </option>
                {providers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} · {p.email}
                  </option>
                ))}
              </select>
            </label>
            <button className="button full" disabled={busy || !providers.length}>
              {busy ? 'Saving…' : 'Assign property'}
              <ArrowRight size={17} />
            </button>
          </form>
        </Modal>
      )}
    </section>
  );
}
const photos = [
  'apartment',
  'interior',
  'living',
  'villa',
  'pool',
  'building',
  'house',
  'office',
  'land',
  'garden',
];
function ListingEditor({
  property,
  close,
  saved,
}: {
  property?: Property;
  close: () => void;
  saved: (p: Property) => void;
}) {
  const { notify } = useStore();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [image, setImage] = useState(property?.images[0] || '/images/apartment.jpg');
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError('');
    setBusy(true);
    const values = Object.fromEntries(new FormData(e.currentTarget));
    const data = {
      ...values,
      price: Number(values.price),
      area: Number(values.area),
      bedrooms: Number(values.bedrooms),
      bathrooms: Number(values.bathrooms),
      amenities: [
        ...new Set(
          String(values.amenities)
            .split(',')
            .map((v) => v.trim())
            .filter(Boolean),
        ),
      ],
      images: [
        image,
        ...(property?.images.slice(1) || ['/images/interior.jpg', '/images/living.jpg']),
      ],
    };
    try {
      const result = await api<{ property: Property }>(
        property ? `/properties/${property.id}` : '/properties',
        json(property ? 'PATCH' : 'POST', data),
      );
      saved(result.property);
      notify(
        property
          ? 'Your property details are up to date.'
          : 'Your listing is live. A new beginning awaits.',
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={property ? 'A little update to your space.' : 'Introduce your property.'}
      close={close}
      wide
    >
      <p className="muted">Good details make a great first impression. All prices are in INR.</p>
      <form className="form-stack" onSubmit={submit}>
        <div className="editor-photo">
          <img src={image} alt="Selected illustrative property photo" />
          <label>
            Cover photo
            <select value={image} onChange={(e) => setImage(e.target.value)}>
              {photos.map((p) => (
                <option key={p} value={`/images/${p}.jpg`}>
                  {p[0].toUpperCase() + p.slice(1)}
                </option>
              ))}
            </select>
            <small>Choose an illustrative photo from the demo collection.</small>
          </label>
        </div>
        <label>
          Property name
          <input
            name="title"
            defaultValue={property?.title}
            placeholder="e.g. The Willow Residences"
            minLength={5}
            maxLength={120}
            required
          />
        </label>
        <div className="form-grid">
          <label>
            Neighbourhood
            <input
              name="location"
              defaultValue={property?.location}
              placeholder="e.g. Whitefield"
              minLength={2}
              maxLength={80}
              required
            />
          </label>
          <label>
            Property type
            <select name="type" defaultValue={property?.type || 'Apartment'}>
              {propertyTypes.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
        </div>
        <label>
          Address
          <input
            name="address"
            defaultValue={property?.address}
            placeholder="Street, neighbourhood, Bengaluru"
            minLength={10}
            maxLength={240}
            required
          />
        </label>
        <div className="form-grid">
          <label>
            Transaction
            <select name="transactionType" defaultValue={property?.transactionType || 'buy'}>
              <option value="buy">For sale</option>
              <option value="rent">For rent</option>
            </select>
          </label>
          <label>
            Price (₹, monthly for rentals)
            <input
              name="price"
              type="number"
              min="1"
              max="100000000000"
              step="1"
              defaultValue={property?.price}
              required
            />
          </label>
        </div>
        <div className="form-grid three">
          <label>
            Bedrooms
            <input
              name="bedrooms"
              type="number"
              min="0"
              max="20"
              defaultValue={property?.bedrooms ?? 2}
              required
            />
          </label>
          <label>
            Bathrooms
            <input
              name="bathrooms"
              type="number"
              min="0"
              max="20"
              defaultValue={property?.bathrooms ?? 2}
              required
            />
          </label>
          <label>
            Area (sq.ft)
            <input
              name="area"
              type="number"
              min="50"
              max="10000000"
              defaultValue={property?.area ?? 1250}
              required
            />
          </label>
        </div>
        <label>
          Description
          <textarea
            name="description"
            rows={4}
            minLength={30}
            maxLength={5000}
            defaultValue={property?.description}
            placeholder="What makes this place special? Include at least 30 characters."
            required
          />
        </label>
        <label>
          Amenities (separated by commas)
          <input
            name="amenities"
            defaultValue={
              property?.amenities.join(', ') || 'Covered parking, 24/7 security, Power backup'
            }
            maxLength={1200}
          />
        </label>
        <label>
          Availability
          <select name="status" defaultValue={property?.status || 'available'}>
            <option value="available">Available</option>
            <option value="sold">Sold</option>
            <option value="rented">Rented</option>
          </select>
        </label>
        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}
        <div className="modal-actions">
          <button type="button" className="button outline" onClick={close}>
            Cancel
          </button>
          <button className="button" disabled={busy}>
            {busy ? 'Saving…' : property ? 'Save changes' : 'Publish property'}
            <ArrowUpRight size={17} />
          </button>
        </div>
      </form>
    </Modal>
  );
}

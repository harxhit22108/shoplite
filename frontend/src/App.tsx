import { useEffect, useState } from 'react'
import './App.css'

interface Product {
  id: number
  name: string
  description: string
  price_cents: number
  stock: number
  created_at: string | null
}

function formatPrice(cents: number) {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(cents / 100)
}

function App() {
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function loadProducts() {
    try {
      const res = await fetch('/api/products')
      if (!res.ok) throw new Error('Failed to load products')
      const data = await res.json()
      setProducts(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadProducts() }, [])

  if (loading) return <div className="loader">Loading...</div>
  if (error) return <div className="error">Error: {error}</div>

  return (
    <div className="app">
      <header>
        <h1>ShopLite</h1>
        <p className="tagline">Containerized e-commerce demo</p>
      </header>
      <main>
        <div className="grid">
          {products.map(p => (
            <article key={p.id} className="card">
              <div className="card-body">
                <h2>{p.name}</h2>
                <p className="desc">{p.description}</p>
                <div className="meta">
                  <span className="price">{formatPrice(p.price_cents)}</span>
                  <span className={p.stock > 0 ? 'in-stock' : 'out-stock'}>
                    {p.stock > 0 ? `In stock: ${p.stock}` : 'Out of stock'}
                  </span>
                </div>
              </div>
            </article>
          ))}
        </div>
      </main>
      <footer>
        <small>ShopLite API powered by FastAPI + PostgreSQL + Redis</small>
      </footer>
    </div>
  )
}

export default App

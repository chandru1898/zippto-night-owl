# Data quality

| Step | Rows |
|---|---|
| Raw rows | 340249 |
| After removing duplicates | 336547 |
| After removing test orders | 335647 |
| Delivered orders | 316981 |

UTC rows converted to IST: 102224
City spellings mapped: 13 to 4
Refunds without a delivered order: 0

# Answers

## 1. Delivered orders after cleaning

**316981**

```python
len(d)
```

## 2. Net GMV by city since launch

**{'Bengaluru': 32123772.0, 'Mumbai': 29164027.0, 'Gurugram': 17017373.0, 'Hyderabad': 16815853.0}**

```python
(s.gmv - s.refund).groupby(s.city).sum().sort_values(ascending=False).round(0).to_dict()
```

## 3. Night share of orders (%)

**16.89**

```python
round((s.band == 'night').mean() * 100, 2)
```

## 4. AOV (Rs)

**night 475.08, day 575.30**

```python
two(night.gmv.mean(), day.gmv.mean())
```

## 5. On-time %

**night 80.31%, day 66.58%**

```python
two(night.on_time.mean() * 100, day.on_time.mean() * 100, '%')
```

## 6. Contribution margin per order (Rs)

**night -21.52, day 97.17**

```python
two(margin(night, store_cost.sum()), margin(day, 0))
```

## 7. City with most negative night margin

**{'Hyderabad': -52.14, 'Gurugram': -50.65, 'Mumbai': -9.41, 'Bengaluru': -1.77}**

```python
city_margin.round(2).to_dict()
```

## 8. Night repeat rate (%)

**85.72**

```python
round((per_cust >= 2).mean() * 100, 2)
```

## 9. Refund rate (% of GMV)

**night 2.72%, day 1.81%**

```python
two(night.refund.sum() / night.gmv.sum() * 100, day.refund.sum() / day.gmv.sum() * 100, '%')
```

## 10. Duplicate rows removed

**3702**

```python
dups
```

## 11. Raw rows stamped in UTC

**102224**

```python
int(utc.sum())
```

## 12. Night orders per assigned user

**free 0.7467, control 0.6501, lift 14.85%**

```python
f"free {per_user['free_delivery']:.4f}, control {per_user['control']:.4f}, lift {lift:.2f}%"
```

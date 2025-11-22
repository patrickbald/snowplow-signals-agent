# Signals Attributes Reference

This document describes the Snowplow Signals attributes available from the demo e-commerce store.

## Demo Store Repository

The demo store that generates these events: [signals-ecommerce-demo-pb](https://github.com/patrickbald/signals-ecommerce-demo-pb)

## Available Attributes

These attributes are calculated by Snowplow Signals in real-time based on events from the demo store:

### `count_product_views`
- **Type**: `int32`
- **Description**: Number of product view events
- **Event Source**: Product view ecommerce actions
- **Use Case**: Measure user engagement and browsing behavior

### `count_add_to_cart`
- **Type**: `int32`
- **Description**: Number of add-to-cart events
- **Event Source**: Add to cart ecommerce actions
- **Use Case**: Track purchase intent

### `total_cart_value`
- **Type**: `float64`
- **Description**: Sum of prices from add-to-cart events
- **Event Source**: Add to cart ecommerce actions (price field)
- **Use Case**: Calculate potential revenue, identify high-value users

## Interventions

The demo store has these interventions configured:

### `cart_abandonment`
- **Trigger**: `count_add_to_cart > 0`
- **Message**: "Don't forget your items in cart!"

### `discount`
- **Trigger**: `count_product_views > 3`
- **Message**: "10% off your next purchase!"

### `free_shipping`
- **Trigger**: `total_cart_value > 100`
- **Message**: "Free shipping on orders over $100!"

## Attribute Key

The demo store uses **`domain_userid`** as the attribute key for tracking users across sessions.

## Configuration Location

For full attribute and intervention definitions, see:
- Demo store repo: `signals/attributes_and_interventions.ipynb`

## Extending Attributes

To add more attributes for the agent to query:

1. Define new attributes in the demo store's Signals configuration
2. Deploy to your Signals instance
3. Update this reference document
4. Agent will automatically have access via Signals API
#!/usr/bin/env python3
"""
Food Delivery Data Merger
==========================
This script merges data from three sources:
- orders.csv: Order transactions
- users.json: User information
- restaurants.sql: Restaurant details

Output: final_food_delivery_dataset.csv in the output/ directory
"""

import pandas as pd
import json
import sqlite3
import os
from datetime import datetime


def load_orders_data(filepath='orders.csv'):
    """
    Load orders data from CSV file.
    
    Args:
        filepath (str): Path to orders.csv file
        
    Returns:
        pandas.DataFrame: Orders dataframe
    """
    print("Loading orders data...")
    orders_df = pd.read_csv(filepath)
    print(f"  ✓ Loaded {len(orders_df)} orders")
    return orders_df


def load_users_data(filepath='users.json'):
    """
    Load users data from JSON file.
    
    Args:
        filepath (str): Path to users.json file
        
    Returns:
        pandas.DataFrame: Users dataframe
    """
    print("Loading users data...")
    with open(filepath, 'r') as f:
        users_data = json.load(f)
    users_df = pd.DataFrame(users_data)
    print(f"  ✓ Loaded {len(users_df)} users")
    return users_df


def load_restaurants_data(filepath='restaurants.sql'):
    """
    Load restaurants data from SQL file.
    
    Args:
        filepath (str): Path to restaurants.sql file
        
    Returns:
        pandas.DataFrame: Restaurants dataframe
    """
    print("Loading restaurants data...")
    
    # Create an in-memory SQLite database
    conn = sqlite3.connect(':memory:')
    
    # Read and execute SQL file
    with open(filepath, 'r') as f:
        sql_script = f.read()
    
    conn.executescript(sql_script)
    
    # Query the restaurants table
    restaurants_df = pd.read_sql_query("SELECT * FROM restaurants", conn)
    conn.close()
    
    print(f"  ✓ Loaded {len(restaurants_df)} restaurants")
    return restaurants_df


def merge_datasets(orders_df, users_df, restaurants_df):
    """
    Merge orders, users, and restaurants datasets.
    
    Args:
        orders_df (pandas.DataFrame): Orders data
        users_df (pandas.DataFrame): Users data
        restaurants_df (pandas.DataFrame): Restaurants data
        
    Returns:
        pandas.DataFrame: Merged dataset
    """
    print("\nMerging datasets...")
    
    # Merge orders with users on user_id
    print("  Merging orders with users...")
    merged_df = pd.merge(
        orders_df,
        users_df,
        on='user_id',
        how='left'
    )
    print(f"  ✓ After merging with users: {len(merged_df)} rows")
    
    # Merge with restaurants on restaurant_id
    print("  Merging with restaurants...")
    merged_df = pd.merge(
        merged_df,
        restaurants_df,
        on='restaurant_id',
        how='left',
        suffixes=('', '_restaurant')
    )
    print(f"  ✓ After merging with restaurants: {len(merged_df)} rows")
    
    # Remove duplicate restaurant_name column if exists
    if 'restaurant_name_restaurant' in merged_df.columns:
        merged_df = merged_df.drop('restaurant_name_restaurant', axis=1)
    
    return merged_df


def add_derived_columns(df):
    """
    Add derived columns to enhance the dataset.
    
    Args:
        df (pandas.DataFrame): Merged dataset
        
    Returns:
        pandas.DataFrame: Dataset with derived columns
    """
    print("\nAdding derived columns...")
    
    # Convert order_date to datetime
    df['order_date'] = pd.to_datetime(df['order_date'], format='%d-%m-%Y')
    
    # Extract date components
    df['order_year'] = df['order_date'].dt.year
    df['order_month'] = df['order_date'].dt.month
    df['order_day'] = df['order_date'].dt.day
    df['order_day_of_week'] = df['order_date'].dt.day_name()
    
    # Add quarter
    df['order_quarter'] = df['order_date'].dt.quarter
    
    # Add rating category
    df['rating_category'] = pd.cut(
        df['rating'],
        bins=[0, 3.5, 4.0, 4.5, 5.0],
        labels=['3.0-3.5', '3.6-4.0', '4.1-4.5', '4.6-5.0'],
        include_lowest=True
    )
    
    # Add order value category
    df['order_value_category'] = pd.cut(
        df['total_amount'],
        bins=[0, 500, 1000, 1500, float('inf')],
        labels=['Low (<500)', 'Medium (500-1000)', 'High (1000-1500)', 'Very High (>1500)']
    )
    
    print("  ✓ Added date-related columns")
    print("  ✓ Added rating category")
    print("  ✓ Added order value category")
    
    return df


def generate_summary_statistics(df):
    """
    Generate and print summary statistics.
    
    Args:
        df (pandas.DataFrame): Final merged dataset
    """
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)
    
    print(f"\nDataset Overview:")
    print(f"  Total Orders: {len(df)}")
    print(f"  Unique Users: {df['user_id'].nunique()}")
    print(f"  Unique Restaurants: {df['restaurant_id'].nunique()}")
    print(f"  Date Range: {df['order_date'].min().date()} to {df['order_date'].max().date()}")
    
    print(f"\nRevenue Statistics:")
    print(f"  Total Revenue: ₹{df['total_amount'].sum():,.2f}")
    print(f"  Average Order Value: ₹{df['total_amount'].mean():.2f}")
    print(f"  Median Order Value: ₹{df['total_amount'].median():.2f}")
    print(f"  Min Order Value: ₹{df['total_amount'].min():.2f}")
    print(f"  Max Order Value: ₹{df['total_amount'].max():.2f}")
    
    print(f"\nMembership Distribution:")
    membership_counts = df['membership'].value_counts()
    for membership, count in membership_counts.items():
        print(f"  {membership}: {count} orders ({count/len(df)*100:.1f}%)")
    
    print(f"\nCity Distribution:")
    city_counts = df['city'].value_counts()
    for city, count in city_counts.items():
        print(f"  {city}: {count} orders ({count/len(df)*100:.1f}%)")
    
    print(f"\nCuisine Distribution:")
    cuisine_counts = df['cuisine'].value_counts()
    for cuisine, count in cuisine_counts.items():
        print(f"  {cuisine}: {count} orders ({count/len(df)*100:.1f}%)")
    
    print(f"\nTop 5 Restaurants by Orders:")
    top_restaurants = df['restaurant_name'].value_counts().head(5)
    for i, (restaurant, count) in enumerate(top_restaurants.items(), 1):
        print(f"  {i}. {restaurant}: {count} orders")
    
    print("\n" + "="*70)


def save_dataset(df, output_path='output/final_food_delivery_dataset.csv'):
    """
    Save the final merged dataset to CSV.
    
    Args:
        df (pandas.DataFrame): Final dataset
        output_path (str): Output file path
    """
    print(f"\nSaving final dataset to {output_path}...")
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Save to CSV
    df.to_csv(output_path, index=False)
    
    file_size = os.path.getsize(output_path) / (1024 * 1024)  # Convert to MB
    print(f"  ✓ Saved successfully!")
    print(f"  File size: {file_size:.2f} MB")
    print(f"  Total rows: {len(df)}")
    print(f"  Total columns: {len(df.columns)}")


def main():
    """
    Main execution function.
    """
    print("="*70)
    print("FOOD DELIVERY DATA MERGER")
    print("="*70)
    print()
    
    # Load data
    orders_df = load_orders_data('orders.csv')
    users_df = load_users_data('users.json')
    restaurants_df = load_restaurants_data('restaurants.sql')
    
    # Merge datasets
    merged_df = merge_datasets(orders_df, users_df, restaurants_df)
    
    # Add derived columns
    final_df = add_derived_columns(merged_df)
    
    # Generate summary statistics
    generate_summary_statistics(final_df)
    
    # Save final dataset
    save_dataset(final_df)
    
    print("\n" + "="*70)
    print("DATA MERGING COMPLETED SUCCESSFULLY!")
    print("="*70)
    print()
    print("Output file: output/final_food_delivery_dataset.csv")
    print()
    print("Column Guide:")
    print("  From orders.csv: order_id, user_id, restaurant_id, order_date, total_amount")
    print("  From users.json: name, city, membership")
    print("  From restaurants.sql: restaurant_name, cuisine, rating")
    print("  Derived columns: order_year, order_month, order_day, order_day_of_week,")
    print("                   order_quarter, rating_category, order_value_category")
    print()


if __name__ == "__main__":
    main()

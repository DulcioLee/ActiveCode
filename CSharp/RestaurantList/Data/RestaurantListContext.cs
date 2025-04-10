using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using RestaurantList.Models;

namespace RestaurantList.Data
{
    public class RestaurantListContext : DbContext
    {
        public RestaurantListContext(DbContextOptions<RestaurantListContext> options)
            : base(options)
        {

        }
        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            modelBuilder.Entity<RestaurantDish>()
                .HasKey(rd => new { rd.RestaurantId, rd.DishId });
            
            modelBuilder.Entity<RestaurantDish>()
                .HasOne(r => r.Restaurant)
                .WithMany(rd => rd.RestaurantDishes)
                .HasForeignKey(r => r.RestaurantId);

            modelBuilder.Entity<RestaurantDish>()
                .HasOne(d => d.Dish)
                .WithMany(rd => rd.RestaurantDishes)
                .HasForeignKey(d => d.DishId);  

            modelBuilder.Entity<Restaurant>().HasData(
                new Restaurant { Id = 1, Name = "Restaurant A", ImageUrl = "https://example.com/imageA.jpg", Address = "123 Main St" },
                new Restaurant { Id = 2, Name = "Restaurant B", ImageUrl = "https://example.com/imageB.jpg", Address = "456 Elm St" }
            );
            modelBuilder.Entity<Dish>().HasData(
                new Dish { Id = 1, Name = "Dish A", Price = 10.99m },
                new Dish { Id = 2, Name = "Dish B", Price = 12.99m }
            ); 

            base.OnModelCreating(modelBuilder);         
        }
        public DbSet<Restaurant> Restaurants { get; set; }
        public DbSet<Dish> Dishes { get; set; }     
        public DbSet<RestaurantDish> RestaurantDishes { get; set; }
    }
}
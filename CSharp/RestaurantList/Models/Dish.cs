using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace RestaurantList.Models
{
    public class Dish
    {
        public int Id { get; set; }
        public required string Name { get; set; }    
        public decimal Price { get; set; }
        public required List<RestaurantDish> RestaurantDishes { get; set; }
    }
}